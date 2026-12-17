#!/usr/bin/env python3
"""Sichert den Hex-Verlauf, damit keine Diktate verloren gehen.

1. Führt ~/.local/share/hex/history.json in data/diktate.jsonl zusammen (ein Diktat pro Zeile,
   Schlüssel ist die Hex-`id`; vorhandene Einträge bleiben, neue kommen dazu).
2. Spiegelt Hex' Datenordner ohne Modelle, Logs und Sperrdateien nach data/hex-spiegel/
   (ohne --delete: was Hex löscht, bleibt in der Sicherung).
"""

import json
import subprocess
import sys
from pathlib import Path

HEX = Path.home() / ".local/share/hex"
PROJEKT = Path(__file__).resolve().parent.parent
DATEN = PROJEKT / "data"
ARCHIV = DATEN / "diktate.jsonl"


def verlauf_zusammenfuehren() -> tuple[int, int]:
    neu = json.loads((HEX / "history.json").read_text())["entries"]
    bekannt: dict[int, dict] = {}
    if ARCHIV.exists():
        for zeile in ARCHIV.read_text().splitlines():
            if zeile.strip():
                eintrag = json.loads(zeile)
                bekannt[eintrag["id"]] = eintrag
    vorher = len(bekannt)
    for eintrag in neu:
        bekannt.setdefault(eintrag["id"], eintrag)
    tmp = ARCHIV.with_suffix(".tmp")
    with tmp.open("w") as f:
        for eintrag in sorted(bekannt.values(), key=lambda e: e["timestamp_ms"]):
            f.write(json.dumps(eintrag, ensure_ascii=False) + "\n")
    tmp.replace(ARCHIV)
    return len(bekannt) - vorher, len(bekannt)


def ordner_spiegeln() -> None:
    subprocess.run(
        [
            "rsync", "-a",
            "--exclude", "models/", "--exclude", "logs/", "--exclude", "*.lock",
            f"{HEX}/", f"{DATEN / 'hex-spiegel'}/",
        ],
        check=True,
    )


def main() -> int:
    DATEN.mkdir(exist_ok=True)
    dazu, gesamt = verlauf_zusammenfuehren()
    ordner_spiegeln()
    print(f"Diktate: {dazu} neu, {gesamt} gesamt in {ARCHIV}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
