#!/usr/bin/env python3
"""Lässt ein Spracherkennungsmodell in Hex die 50 neuen Testaufnahmen erkennen und misst die Zeit.

  python3 asr_messen.py parakeet_v3      (IDs: `hex model list`, Modell muss installiert sein)

Nutzt das laufende Hex (`hex transcribe`): nichts wird eingefügt oder im Verlauf gespeichert.
Ergebnis: data/asr/<modell>.jsonl ({"id", "text", "ms"}); die Zeit enthält den Aufruf selbst (wenige ms).
"""

import json
import statistics
import subprocess
import sys
import time

from gemeinsam import DATEN, lese_jsonl

AUDIO = DATEN / "hex-spiegel/history-audio"


def erkenne(modell: str, nr: int) -> tuple[str, float]:
    start = time.perf_counter()
    lauf = subprocess.run(["hex", "transcribe", "--model", modell, "--language", "de", str(AUDIO / f"{nr}.wav")],
                          capture_output=True, text=True, timeout=300)
    if lauf.returncode:
        raise SystemExit(f"hex transcribe: {lauf.stderr[-300:]}")
    return lauf.stdout.strip(), (time.perf_counter() - start) * 1000


def main() -> int:
    modell = sys.argv[1]
    ids = [d["id"] for d in lese_jsonl(DATEN / "test2_roh.jsonl")]
    erkenne(modell, ids[0])  # Aufwärmen: lädt das Modell
    ergebnis = [dict(zip(("id", "text", "ms"), (i, *erkenne(modell, i)))) for i in ids]
    (DATEN / "asr").mkdir(exist_ok=True)
    (DATEN / "asr" / f"{modell}.jsonl").write_text(
        "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in ergebnis))
    ms = sorted(e["ms"] for e in ergebnis)
    print(f"{modell}: Median {statistics.median(ms):.0f} ms, p95 {ms[int(0.95 * (len(ms) - 1))]:.0f} ms")
    return 0


if __name__ == "__main__":
    sys.exit(main())
