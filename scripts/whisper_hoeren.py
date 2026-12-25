#!/usr/bin/env python3
"""Zweite Hörung: lässt Whisper large-v3 lokal alle Diktate mit Audio noch einmal erkennen (Entscheidung 44).

Aufruf mit der eigenen Umgebung:  ~/.local/venvs/whisper/bin/python whisper_hoeren.py
Ergebnis: data/whisper.jsonl ({"id", "whisper"}). Neu startbar, fertige Diktate werden übersprungen.
"""

import ctypes
import site
import sys
import time
import wave
from pathlib import Path

import numpy as np

# CUDA-Bibliotheken aus der Umgebung laden, bevor ctranslate2 sie sucht.
for ordner in site.getsitepackages():
    for muster in ("nvidia/cublas/lib/libcublas*.so.12", "nvidia/cudnn/lib/libcudnn*.so.9"):
        for lib in sorted(Path(ordner).glob(muster)):
            ctypes.CDLL(str(lib), mode=ctypes.RTLD_GLOBAL)

from faster_whisper import WhisperModel  # noqa: E402

from gemeinsam import DATEN, DEUTSCHE_ERKENNER, haenge_an, lese_jsonl  # noqa: E402

AUDIO = DATEN / "hex-spiegel/history-audio"
ZIEL = DATEN / "whisper.jsonl"


def lade(pfad: Path) -> np.ndarray:
    """Hex speichert 16 kHz, mono, 16 Bit; direkt lesen (faster-whisper 1.2.1 verträgt sich nicht mit neuem PyAV)."""
    with wave.open(str(pfad)) as w:
        if (w.getframerate(), w.getnchannels(), w.getsampwidth()) != (16000, 1, 2):
            raise ValueError(f"{pfad.name}: unerwartetes Format {w.getparams()}")
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768


def main() -> int:
    fertig = {e["id"] for e in lese_jsonl(ZIEL)}
    offen = [d for d in lese_jsonl(DATEN / "diktate.jsonl")
             if d["model"] in DEUTSCHE_ERKENNER and d["id"] not in fertig and d["audio_ms"] < 600_000
             and (AUDIO / f"{d['id']}.wav").exists()]
    print(f"{len(fertig)} fertig, {len(offen)} offen", flush=True)
    modell = WhisperModel("Systran/faster-whisper-large-v3", device="cuda", compute_type="int8_float16",
                          local_files_only=True)
    start = time.time()
    for nr, d in enumerate(offen, 1):
        teile, _ = modell.transcribe(lade(AUDIO / f"{d['id']}.wav"), language="de", beam_size=5,
                                     vad_filter=True, condition_on_previous_text=False)
        haenge_an(ZIEL, {"id": d["id"], "whisper": " ".join(t.text.strip() for t in teile)})
        if nr % 25 == 0:
            print(f"{nr}/{len(offen)}  {time.time() - start:.0f} s", flush=True)
    print("fertig")
    return 0


if __name__ == "__main__":
    sys.exit(main())
