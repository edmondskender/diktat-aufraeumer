"""Führt Basismodell (bf16) und trainierten LoRA-Adapter zu einem vollständigen Modell zusammen.

Lädt das Basismodell bewusst in bfloat16 (nicht 4 Bit, auch nach QLoRA-Training),
wendet ``merge_and_unload()`` an und speichert Gewichte sowie Tokenizer samt Chat-Template.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

STANDARD_MODELL = "Qwen/Qwen3.5-2B"


def basismodell_ermitteln(adapter_dir: Path, vorgabe: str | None) -> str:
    if vorgabe:
        return vorgabe
    cfg_pfad = adapter_dir / "adapter_config.json"
    if cfg_pfad.is_file():
        cfg = json.loads(cfg_pfad.read_text(encoding="utf-8"))
        name = cfg.get("base_model_name_or_path")
        if name:
            return str(name)
    return STANDARD_MODELL


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Führt Qwen3.5-2B (bf16) mit einem LoRA-Adapter zusammen und speichert das Modell."
    )
    parser.add_argument(
        "--adapter",
        type=Path,
        required=True,
        help="Ordner mit dem trainierten LoRA-Adapter (enthält adapter_config.json).",
    )
    parser.add_argument(
        "--ausgabe",
        type=Path,
        required=True,
        help="Zielordner für das zusammengeführte Modell (safetensors + Tokenizer).",
    )
    parser.add_argument(
        "--basismodell",
        type=str,
        default=None,
        help=f"Basismodell-ID (Standard: aus adapter_config.json bzw. {STANDARD_MODELL}).",
    )
    parser.add_argument(
        "--geraet",
        type=str,
        default="cpu",
        help="Gerät für den Merge (Standard: cpu, spart GPU-VRAM auf geteiltem Server).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    adapter_dir = args.adapter.resolve()
    ausgabe_dir = args.ausgabe.resolve()

    if not (adapter_dir / "adapter_config.json").is_file():
        raise FileNotFoundError(f"Kein LoRA-Adapter unter {adapter_dir} gefunden.")

    basismodell = basismodell_ermitteln(adapter_dir, args.basismodell)
    start = time.perf_counter()

    print(f"Basismodell (bf16): {basismodell}")
    print(f"Adapter:            {adapter_dir}")
    print(f"Gerät:              {args.geraet}")

    basis = AutoModelForCausalLM.from_pretrained(
        basismodell,
        dtype=torch.bfloat16,
        device_map=args.geraet,
    )

    modell = PeftModel.from_pretrained(basis, str(adapter_dir))
    zusammengefuehrt = modell.merge_and_unload()

    ausgabe_dir.mkdir(parents=True, exist_ok=True)
    zusammengefuehrt.save_pretrained(ausgabe_dir, safe_serialization=True)

    # Tokenizer mit Chat-Template übernehmen (aus Adapter-Ordner, sonst Basismodell)
    tok_quelle = (
        str(adapter_dir)
        if (adapter_dir / "tokenizer_config.json").is_file()
        else basismodell
    )
    tokenizer = AutoTokenizer.from_pretrained(tok_quelle)
    if not getattr(tokenizer, "chat_template", None):
        basis_tok = AutoTokenizer.from_pretrained(basismodell)
        tokenizer.chat_template = basis_tok.chat_template
    tokenizer.save_pretrained(ausgabe_dir)

    dauer = time.perf_counter() - start
    groesse_mb = sum(
        p.stat().st_size for p in ausgabe_dir.rglob("*") if p.is_file()
    ) / (1024**2)

    print(
        f"Fertig in {dauer:.1f} s: {ausgabe_dir} ({groesse_mb:.1f} MB, "
        f"Architektur: {zusammengefuehrt.config.architectures})"
    )


if __name__ == "__main__":
    main()
