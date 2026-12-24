#!/usr/bin/env python3
"""Friert 50 neue Diktate mit Audio als zweiten Test ein (Entscheidung 50).

Schreibt data/test2_ids.json und data/test2_roh.jsonl (schreibgeschützt). Läuft nur einmal.
Kandidaten: Parakeet v3, mit Audio, noch nicht gelabelt, nicht im ersten Test, 4 bis 600 Wörter.
Nach Länge geschichtet; lange sind leicht überbetont, damit die Absatzregel messbar ist.
"""

import json
import random
import sys

from gemeinsam import DATEN, lese_jsonl

SCHICHTEN = [(4, 30, 26), (31, 60, 13), (61, 600, 11)]  # von, bis, Anzahl
SEED = 20261224
AUDIO = DATEN / "hex-spiegel/history-audio"


def main() -> int:
    ids_datei, roh_datei = DATEN / "test2_ids.json", DATEN / "test2_roh.jsonl"
    if ids_datei.exists():
        print(f"{ids_datei} gibt es schon, nichts geändert")
        return 1
    belegt = set(json.loads((DATEN / "test_ids.json").read_text()))
    belegt |= {e["id"] for e in lese_jsonl(DATEN / "train_echt.jsonl")}
    kandidaten = [d for d in lese_jsonl(DATEN / "diktate.jsonl")
                  if d["model"] == "Parakeet v3" and d["id"] not in belegt and (AUDIO / f"{d['id']}.wav").exists()]
    zufall = random.Random(SEED)
    wahl = []
    for von, bis, n in SCHICHTEN:
        schicht = [d for d in kandidaten if von <= len(d["raw_text"].split()) <= bis]
        wahl += zufall.sample(schicht, n)
        print(f"{von}–{bis} Wörter: {n} von {len(schicht)}")
    wahl.sort(key=lambda d: d["id"])
    ids_datei.write_text(json.dumps([d["id"] for d in wahl]))
    with roh_datei.open("w") as f:
        for d in wahl:
            f.write(json.dumps({"id": d["id"], "raw_text": d["raw_text"]}, ensure_ascii=False) + "\n")
    ids_datei.chmod(0o444)
    roh_datei.chmod(0o444)
    print(f"{len(wahl)} Diktate eingefroren, {len(kandidaten) - len(wahl)} bleiben fürs Training")
    return 0


if __name__ == "__main__":
    sys.exit(main())
