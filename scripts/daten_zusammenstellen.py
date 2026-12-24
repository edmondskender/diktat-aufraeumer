#!/usr/bin/env python3
"""Baut data/train.jsonl, data/train_x3.jsonl (echte Paare dreifach) und data/val.jsonl.

- Echte Diktate: Codex-Labels (strittig.py). Einige Fälle direkt, strittige nur mit Entscheidung des Nutzers
  (data/strittig_entscheidungen.jsonl). Was offen ist, bleibt draußen (Entscheidung 54).
- Synthetische: neues Codex-Label, falls vorhanden, sonst das alte von Claude (Entscheidung 51).
- Raus: klare Fehler (`verdacht` leer/mehrzeilig/länger). Andere Verdachtsfälle werden aufgelistet.
- Bricht ab, wenn ein Testdiktat auftaucht. Validierung bleibt eingefroren (data/val_schluessel.json).
- Jedes Beispiel trägt seinen Systemprompt mit Begriffsliste (Entscheidung 49): zur Hälfte die ganze Liste,
  sonst ein zufälliger Ausschnitt. Begriffe, die in der Lösung vorkommen, sind immer dabei, damit das Modell
  lernt, in der Liste nachzusehen. Die Validierung bekommt die ganze Liste, wie im Alltag.

Format pro Zeile: {"system", "roh", "sauber", "quelle"}.
"""

import json
import random
import re
import sys

from claude_trainingsdaten import verdacht
from codex_labels import verb_umgestellt, verschoben
from gemeinsam import DATEN, alle_test_ids, begriffsliste, lese_jsonl, system_mit_begriffen
from strittig import aufteilen, flach

RAUS = ("leer", "mehrzeilig", "länger")
SEED = 20261224


def echte() -> tuple[list[tuple[str, dict]], int]:
    einig, strittig = aufteilen()
    wahl = {e["id"]: e["sauber"] for e in lese_jsonl(DATEN / "strittig_entscheidungen.jsonl")}
    # Die Fassung des Nutzers hat immer Vorrang, auch bei einigen Fällen; None heißt weglassen.
    paare = [(f, wahl.get(f["id"], f["a"])) for f in einig] + [(f, wahl.get(f["id"])) for f in strittig]
    paare = [(f, s) for f, s in paare if s]
    if verboten := alle_test_ids() & {f["id"] for f, _ in paare}:
        raise SystemExit(f"Abbruch: Testdiktate in den Trainingsdaten: {sorted(verboten)}")
    return [(f"echt-{f['id']}", {"roh": f["roh"], "sauber": s, "quelle": "echt"}) for f, s in paare], \
        len(strittig) - sum(f["id"] in wahl for f in strittig)


def synthetische() -> list[tuple[str, dict]]:
    neu = {e["nr"]: e["sauber"] for e in lese_jsonl(DATEN / "codex_labels.jsonl") if e["art"] == "synth"}
    liste, ohne, umgestellt = [], 0, 0
    for e in lese_jsonl(DATEN / "train_synth.jsonl"):
        sauber = neu.get(e["nr"])
        if sauber is None and (len(e["roh"].split()) > 80 or verschoben(e["roh"], e["sauber"])):
            ohne += 1  # müsste neu gelabelt werden, ist es aber noch nicht
            continue
        if verb_umgestellt(e["roh"], sauber or e["sauber"]):
            umgestellt += 1  # auch nach neuem Label noch umgestellt: lieber weglassen
            continue
        liste.append((f"synth-{e['nr']}", {"roh": e["roh"], "sauber": sauber or e["sauber"], "quelle": "synth"}))
    if umgestellt:
        print(f"{umgestellt} synthetische mit umgestelltem Verb ausgelassen")
    if ohne:
        print(f"Achtung: {ohne} synthetische ohne neues Label ausgelassen (codex_labels.py synth)")
    return liste


def main() -> int:
    echt, offen = echte()
    if offen:
        print(f"{offen} strittige echte Diktate ohne Entscheidung ausgelassen (pruefseite.py)")
    alle = []
    for schl, e in echt + synthetische():
        v = verdacht(e["roh"], flach(e["sauber"]))
        if v:
            print(f"{'raus' if v.startswith(RAUS) else 'drin'}   {schl}: {v}")
        if not v.startswith(RAUS):
            alle.append((schl, e))

    zufall, liste = random.Random(SEED), begriffsliste()

    def mit_system(e: dict) -> dict:
        begriffe = liste
        if zufall.random() < 0.5:
            n = zufall.randint(5, len(liste))
            gewaehlt = set(zufall.sample(range(len(liste)), n))
            begriffe = [x for i, x in enumerate(liste)
                        if i in gewaehlt or re.search(rf"(?<!\w){re.escape(x[0])}(?!\w)", e["sauber"])]
            zufall.shuffle(begriffe)
        return {"system": system_mit_begriffen(begriffe), **e}

    eingefroren = set(json.loads((DATEN / "val_schluessel.json").read_text()))
    ganz = system_mit_begriffen(liste)
    val = [{"system": ganz, **e} for s, e in alle if s in eingefroren]
    if len(val) != len(eingefroren):
        print(f"Achtung: {len(eingefroren) - len(val)} eingefrorene Validierungsfälle fehlen")
    rest = [e for s, e in alle if s not in eingefroren]
    train = [mit_system(e) for e in rest]
    # Die Wiederholungen bekommen jeweils einen anderen Ausschnitt der Liste.
    train_x3 = train + [mit_system(e) for e in rest if e["quelle"] == "echt" for _ in range(2)]

    for name, daten in (("train.jsonl", train), ("train_x3.jsonl", train_x3), ("val.jsonl", val)):
        zufall.shuffle(daten)
        (DATEN / name).write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in daten))
        n = sum(e["quelle"] == "echt" for e in daten)
        print(f"{name}: {len(daten)} Beispiele ({n} echt, {len(daten) - n} synthetisch)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
