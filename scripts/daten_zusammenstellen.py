#!/usr/bin/env python3
"""Baut aus den Claude-Daten die Dateien fürs Training: data/train.jsonl und data/val.jsonl.

- Quelle: data/train_echt.jsonl (echte Diktate) und data/train_synth.jsonl (synthetische).
- Raus: Einträge mit klarem Fehler (`verdacht` leer/mehrzeilig/länger). Andere Verdachtsfälle
  („stark gekürzt“, „neue Wörter“) waren beim Durchsehen am 17.12. Fehlalarme und bleiben drin;
  sie werden aber aufgelistet, damit man sie bei neuen Daten wieder ansieht.
- Sicherheit: bricht ab, wenn eine Test-ID auftaucht (Testdiktate nie ins Training).
- Validierung: 15 echte + 135 synthetische, fest gezogen (Seed), damit Läufe vergleichbar bleiben.
  Beim ersten Lauf werden ihre Schlüssel in data/val_schluessel.json eingefroren. Spätere Läufe
  (Nachtraining mit mehr Diktaten) behalten genau diese Validierung; alles Neue geht ins Training.

Format pro Zeile: {"roh", "sauber", "quelle"} (train_lora.py braucht nur roh und sauber).
"""

import json
import random
import sys

from gemeinsam import DATEN, lese_jsonl

RAUS = ("leer", "mehrzeilig", "länger")
VAL_ECHT, VAL_SYNTH, SEED = 15, 135, 20261217


def main() -> int:
    test_ids = set(json.loads((DATEN / "test_ids.json").read_text()))
    echt = lese_jsonl(DATEN / "train_echt.jsonl")
    synth = lese_jsonl(DATEN / "train_synth.jsonl")
    if verboten := test_ids & {e["id"] for e in echt}:
        raise SystemExit(f"Abbruch: Test-IDs in train_echt.jsonl: {sorted(verboten)}")

    def behalten(eintraege: list[dict], quelle: str) -> list[dict]:
        gut = []
        for e in eintraege:
            v = e.get("verdacht", "")
            if v.startswith(RAUS):
                print(f"raus   {quelle} {e.get('id', e.get('nr'))}: {v}")
                continue
            if v:
                print(f"drin   {quelle} {e.get('id', e.get('nr'))}: {v}")
            schl = f"{quelle}-{e.get('id', e.get('nr'))}"
            gut.append((schl, {"roh": e["roh"], "sauber": e["sauber"], "quelle": quelle}))
        return gut

    echt_gut = behalten(echt, "echt")
    synth_gut = behalten(synth, "synth")
    zufall = random.Random(SEED)
    zufall.shuffle(echt_gut)
    zufall.shuffle(synth_gut)
    datei = DATEN / "val_schluessel.json"
    if datei.exists():
        eingefroren = set(json.loads(datei.read_text()))
        alle = echt_gut + synth_gut
        val = [e for e in alle if e[0] in eingefroren]
        train = [e for e in alle if e[0] not in eingefroren]
        if len(val) != len(eingefroren):
            print(f"Achtung: {len(eingefroren) - len(val)} eingefrorene Validierungsfälle fehlen in den Quellen")
    else:
        val = echt_gut[:VAL_ECHT] + synth_gut[:VAL_SYNTH]
        train = echt_gut[VAL_ECHT:] + synth_gut[VAL_SYNTH:]
        datei.write_text(json.dumps([k for k, _ in val]))
        print(f"Validierung eingefroren: {datei}")
    zufall.shuffle(train)
    val = [e for _, e in val]
    train = [e for _, e in train]

    for name, daten in (("train.jsonl", train), ("val.jsonl", val)):
        with (DATEN / name).open("w") as f:
            for e in daten:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")
        n_echt = sum(e["quelle"] == "echt" for e in daten)
        print(f"{name}: {len(daten)} Beispiele ({n_echt} echt, {len(daten) - n_echt} synthetisch)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
