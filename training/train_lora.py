"""LoRA-Training für Qwen3.5-2B (Diktat-Aufräumer): standardmäßig 16 Bit, wahlweise QLoRA (4 Bit).

Erwartet eine JSONL-Eingabe mit den Feldern ``roh`` und ``sauber`` pro Zeile.
Trainiert im Chat-Format mit deaktiviertem Denkmodus (``enable_thinking=False``)
und protokolliert Parameter sowie Metriken in MLflow.
"""

from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

import mlflow
import torch
from datasets import Dataset
from peft import LoraConfig
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
from trl import SFTConfig, SFTTrainer

SYSTEM_PROMPT = "Räume das Diktat auf. Gib nur den aufgeräumten Text aus."
STANDARD_MODELL = "Qwen/Qwen3.5-2B"


def lade_jsonl(pfad: Path) -> Dataset:
    """Liest eine JSONL-Datei mit ``roh`` und ``sauber`` als TRL-Prompt/Completion-Dataset."""
    zeilen: list[dict] = []
    with pfad.open("r", encoding="utf-8") as f:
        for nr, rohe_zeile in enumerate(f, start=1):
            rohe_zeile = rohe_zeile.strip()
            if not rohe_zeile:
                continue
            eintrag = json.loads(rohe_zeile)
            if "roh" not in eintrag or "sauber" not in eintrag:
                raise ValueError(
                    f"Zeile {nr} in {pfad} braucht die Schlüssel 'roh' und 'sauber'."
                )
            roh = str(eintrag["roh"]).strip()
            sauber = str(eintrag["sauber"]).strip()
            if not roh or not sauber:
                raise ValueError(f"Zeile {nr} in {pfad} enthält leeres 'roh' oder 'sauber'.")
            zeilen.append(
                {
                    "prompt": [
                        # "system" trägt die wechselnde Begriffsliste (Entscheidung 49)
                        {"role": "system", "content": eintrag.get("system") or SYSTEM_PROMPT},
                        {"role": "user", "content": roh},
                    ],
                    "completion": [
                        {"role": "assistant", "content": sauber},
                    ],
                    "chat_template_kwargs": {"enable_thinking": False},
                }
            )
    if not zeilen:
        raise ValueError(f"Keine gültigen Beispiele in {pfad} gefunden.")
    return Dataset.from_list(zeilen)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Trainiert Qwen3.5-2B mit QLoRA (4 Bit NF4) oder normalem LoRA (16 Bit)."
    )
    parser.add_argument(
        "--daten",
        type=Path,
        required=True,
        help="Pfad zur Trainings-JSONL mit Schlüsseln 'roh' und 'sauber'.",
    )
    parser.add_argument(
        "--eval-daten",
        type=Path,
        default=None,
        help="Optionaler Pfad zu einer Validierungs-JSONL (gleiches Format).",
    )
    parser.add_argument(
        "--ausgabe",
        type=Path,
        default=Path("ausgabe/qlora-probe"),
        help="Zielordner für Checkpoints und den finalen LoRA-Adapter.",
    )
    parser.add_argument(
        "--modell",
        type=str,
        default=STANDARD_MODELL,
        help=f"Hugging-Face-Modell-ID (Standard: {STANDARD_MODELL}).",
    )
    parser.add_argument(
        "--modus",
        choices=["lora16", "qlora"],
        default="lora16",
        help="lora16 = normales LoRA in 16 Bit (bfloat16, Standard), qlora = 4-Bit-NF4 (bitsandbytes).",
    )
    parser.add_argument(
        "--epochen",
        type=float,
        default=3.0,
        help="Anzahl Trainingsepochen (wird ignoriert, wenn --schritte > 0).",
    )
    parser.add_argument(
        "--schritte",
        type=int,
        default=-1,
        help="Maximale Optimierungsschritte (-1 = über --epochen steuern).",
    )
    parser.add_argument("--batch-size", type=int, default=2, help="Batch-Größe pro GPU.")
    parser.add_argument(
        "--grad-accum",
        type=int,
        default=2,
        help="Schritte für Gradienten-Akkumulation.",
    )
    parser.add_argument("--lr", type=float, default=2e-4, help="Lernrate.")
    parser.add_argument(
        "--max-length",
        type=int,
        default=2048,
        help="Maximale Token-Länge pro Beispiel.",
    )
    parser.add_argument("--lora-r", type=int, default=16, help="LoRA-Rang r.")
    parser.add_argument("--lora-alpha", type=int, default=32, help="LoRA-Alpha.")
    parser.add_argument("--lora-dropout", type=float, default=0.05, help="LoRA-Dropout.")
    parser.add_argument(
        "--logging-steps",
        type=int,
        default=1,
        help="Wie oft der Verlust protokolliert wird.",
    )
    parser.add_argument("--seed", type=int, default=42, help="Zufalls-Seed.")
    parser.add_argument(
        "--mlflow-uri",
        type=str,
        default="sqlite:///mlflow.db",
        help="MLflow-Tracking-URI (Standard: sqlite:///mlflow.db).",
    )
    parser.add_argument(
        "--mlflow-experiment",
        type=str,
        default="diktat-aufraeumer",
        help="Name des MLflow-Experiments.",
    )
    parser.add_argument(
        "--run-name",
        type=str,
        default=None,
        help="Optionaler Name für den MLflow-Lauf.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if not torch.cuda.is_available():
        raise RuntimeError(
            "Keine CUDA-GPU verfügbar. Bitte auf dem GPU-Server mit CUDA_VISIBLE_DEVICES ausführen."
        )

    gpu_name = torch.cuda.get_device_name(0)
    bf16_aktiv = torch.cuda.is_bf16_supported()
    compute_dtype = torch.bfloat16 if bf16_aktiv else torch.float16

    print(f"GPU: {gpu_name} | Modus: {args.modus} | Rechentyp: {compute_dtype}")

    train_dataset = lade_jsonl(args.daten)
    eval_dataset = lade_jsonl(args.eval_daten) if args.eval_daten else None
    print(f"Trainingsbeispiele geladen: {len(train_dataset)}")

    tokenizer = AutoTokenizer.from_pretrained(args.modell)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    quantization_config: BitsAndBytesConfig | None = None
    if args.modus == "qlora":
        quantization_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=compute_dtype,
            bnb_4bit_use_double_quant=True,
        )

    model = AutoModelForCausalLM.from_pretrained(
        args.modell,
        dtype=compute_dtype,
        quantization_config=quantization_config,
        device_map={"": 0},
    )
    model.config.use_cache = False

    peft_config = LoraConfig(
        r=args.lora_r,
        lora_alpha=args.lora_alpha,
        lora_dropout=args.lora_dropout,
        bias="none",
        target_modules="all-linear",
        task_type="CAUSAL_LM",
    )

    ausgabe_dir = args.ausgabe.resolve()
    adapter_dir = ausgabe_dir / "adapter"
    ausgabe_dir.mkdir(parents=True, exist_ok=True)

    run_name = args.run_name or f"{args.modus}-{args.daten.stem}"

    os.environ["MLFLOW_TRACKING_URI"] = args.mlflow_uri
    os.environ["MLFLOW_EXPERIMENT_NAME"] = args.mlflow_experiment
    os.environ["MLFLOW_FLATTEN_PARAMS"] = "true"
    mlflow.set_tracking_uri(args.mlflow_uri)
    mlflow.set_experiment(args.mlflow_experiment)

    sft_config = SFTConfig(
        output_dir=str(ausgabe_dir),
        num_train_epochs=args.epochen,
        max_steps=args.schritte,
        per_device_train_batch_size=args.batch_size,
        gradient_accumulation_steps=args.grad_accum,
        learning_rate=args.lr,
        lr_scheduler_type="cosine",
        warmup_steps=0.1,
        logging_steps=args.logging_steps,
        save_strategy="no",
        bf16=bf16_aktiv,
        fp16=not bf16_aktiv,
        activation_checkpointing=True,
        activation_checkpointing_kwargs={"use_reentrant": False},
        optim="paged_adamw_8bit" if args.modus == "qlora" else "adamw_torch",
        max_length=args.max_length,
        completion_only_loss=True,
        report_to="mlflow",
        run_name=run_name,
        seed=args.seed,
        eval_strategy="epoch" if eval_dataset is not None else "no",
    )

    trainer = SFTTrainer(
        model=model,
        args=sft_config,
        train_dataset=train_dataset,
        eval_dataset=eval_dataset,
        processing_class=tokenizer,
        peft_config=peft_config,
    )

    # Kurzer Plausibilitätscheck des ersten Trainingsbeispiels (Denkmodus aus & Completion-only-Loss)
    beispiel0 = trainer.train_dataset[0]
    labels0 = beispiel0.get("labels", [])
    maskierte_tokens = sum(1 for x in labels0 if x == -100)
    aktive_tokens = sum(1 for x in labels0 if x != -100)
    aktive_text = tokenizer.decode([x for x in labels0 if x != -100], skip_special_tokens=False)
    print(
        f"Beispiel 0: {len(beispiel0['input_ids'])} Tokens gesamt "
        f"(Prompt maskiert: {maskierte_tokens}, Antwort im Verlust: {aktive_tokens}, "
        f"Ziel: {aktive_text!r})"
    )

    torch.cuda.reset_peak_memory_stats()
    start_zeit = time.perf_counter()

    with mlflow.start_run(run_name=run_name):
        mlflow.log_params(
            {
                "modus": args.modus,
                "basismodell": args.modell,
                "anzahl_beispiele": len(train_dataset),
                "lora_r": args.lora_r,
                "lora_alpha": args.lora_alpha,
                "gpu_name": gpu_name,
                "enable_thinking": False,
            }
        )

        ergebnis = trainer.train()
        dauer_s = time.perf_counter() - start_zeit

        peak_alloc_mib = torch.cuda.max_memory_allocated() / (1024**2)
        peak_reserved_mib = torch.cuda.max_memory_reserved() / (1024**2)
        schritte = max(1, ergebnis.global_step)
        sekunden_pro_schritt = dauer_s / schritte

        verluste = [e["loss"] for e in trainer.state.log_history if "loss" in e]
        start_loss = verluste[0] if verluste else float("nan")
        end_loss = verluste[-1] if verluste else float("nan")

        trainer.save_model(str(adapter_dir))
        tokenizer.save_pretrained(str(adapter_dir))

        mlflow.log_metrics(
            {
                "dauer_sekunden": dauer_s,
                "sekunden_pro_schritt": sekunden_pro_schritt,
                "peak_vram_allocated_mib": peak_alloc_mib,
                "peak_vram_reserved_mib": peak_reserved_mib,
                "start_loss": start_loss,
                "end_loss": end_loss,
            }
        )

    adapter_groesse_mb = sum(
        p.stat().st_size for p in adapter_dir.rglob("*") if p.is_file()
    ) / (1024**2)

    print("\n=== Zusammenfassung ===")
    print(f"Modus:                {args.modus}")
    print(f"Schritte:             {schritte}")
    print(f"Verlust:              {start_loss:.4f} -> {end_loss:.4f}")
    print(f"Dauer gesamt:         {dauer_s:.2f} s ({sekunden_pro_schritt:.2f} s/Schritt)")
    print(
        f"Peak VRAM:            {peak_alloc_mib:.0f} MiB belegt / {peak_reserved_mib:.0f} MiB reserviert"
    )
    print(f"Adapter gespeichert:  {adapter_dir} ({adapter_groesse_mb:.1f} MB)")


if __name__ == "__main__":
    main()
