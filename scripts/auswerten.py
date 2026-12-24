#!/usr/bin/env python3
"""Wertet alle Varianten in data/ergebnisse/ gegen die Lösungen aus und druckt eine Tabelle.

Qualität (Entscheidung 24) und Zeit (5, 17, 32, 36). Gibt nur Zahlen aus, keine Diktattexte.
Mit --verdacht VARIANTE zeigt es die Fälle „antwortet statt aufzuräumen“ zum Bestätigen.
"""

import argparse
import statistics
import sys

from gemeinsam import DATEN, DOCS, lese_jsonl
from metriken import bewerte, fachbegriffe_treffer

STUFEN = [(0, 30, "bis 30"), (31, 60, "31–60"), (61, 10_000, "über 60")]


def begriffe() -> list[str]:
    liste = []
    for zeile in (DOCS / "fachbegriffe.md").read_text().splitlines():
        if zeile.startswith("| ") and not zeile.startswith("| Richtig") and not zeile.startswith("|---"):
            for b in zeile.split("|")[1].split(","):
                if b.strip():
                    liste.append(b.strip())
    return liste


def p95(werte: list[float]) -> float:
    werte = sorted(werte)
    return werte[min(len(werte) - 1, round(0.95 * (len(werte) - 1)))]


def zeile_variante(name: str, ergebnisse: list[dict], ref: dict, fb: list[str]) -> dict:
    fehler = woerter = zr = zref = zhyp = zuviel = verdacht = fb_ok = fb_alle = 0
    for e in ergebnisse:
        r = ref[e["id"]]
        b = bewerte(r["raw_text"], r["referenz"], e["ausgabe"])
        fehler += b.fehler
        woerter += b.ref_woerter
        zr += b.zeichen_richtig
        zref += b.zeichen_ref
        zhyp += b.zeichen_hyp
        zuviel += b.zu_viel_geloescht > 0
        verdacht += b.antwortet_verdacht
        g, a = fachbegriffe_treffer(fb, r["referenz"], e["ausgabe"])
        fb_ok += g
        fb_alle += a
    praez = zr / zhyp if zhyp else 0
    recall = zr / zref if zref else 0
    zeile = {
        "Variante": name,
        "WER %": 100 * fehler / max(woerter, 1),
        "Satzz. F1 %": 100 * (2 * praez * recall / (praez + recall) if praez + recall else 0),
        "zu viel gelöscht %": 100 * zuviel / len(ergebnisse),
        "Antwort-Verdacht %": 100 * verdacht / len(ergebnisse),
        "Fachbegr. %": 100 * fb_ok / max(fb_alle, 1),
    }
    mit_zeit = [e for e in ergebnisse if e["laeufe"]]
    if mit_zeit:
        gesamt = [statistics.median(l.get("gesamt_ms", l.get("ms")) for l in e["laeufe"]) for e in mit_zeit]
        modell = [statistics.median(l.get("modell_ms", l.get("ms")) for l in e["laeufe"]) for e in mit_zeit]
        drum = [statistics.median(l.get("drumherum_ms", 0.0) for l in e["laeufe"]) for e in mit_zeit]
        zeile |= {
            "ms Median": statistics.median(gesamt),
            "ms p95": p95(gesamt),
            "davon Modell": statistics.median(modell),
            "davon drumherum": statistics.median(drum),
        }
        for lo, hi, label in STUFEN:
            werte = [g for g, e in zip(gesamt, mit_zeit) if lo <= len(ref[e["id"]]["raw_text"].split()) <= hi]
            zeile[f"ms {label}"] = statistics.median(werte) if werte else float("nan")
    return zeile


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--verdacht", help="Variante, deren Verdachtsfälle gezeigt werden")
    p.add_argument("--test", choices=["1", "2"], default="1", help="1 = alte 150, 2 = neue 50 mit Audio")
    a = p.parse_args()
    referenz, ordner = (("test_referenz.jsonl", "ergebnisse") if a.test == "1"
                        else ("test2_referenz.jsonl", "ergebnisse2"))
    ref = {r["id"]: r for r in lese_jsonl(DATEN / referenz)}
    if not ref:
        print(f"data/{referenz} fehlt: erst die Lösungen prüfen (Test 1: referenz_einlesen.py, Test 2: pruefseite.py)")
        return 1
    fb = begriffe()

    if a.verdacht:
        for e in lese_jsonl(DATEN / ordner / f"{a.verdacht}.jsonl"):
            r = ref[e["id"]]
            if bewerte(r["raw_text"], r["referenz"], e["ausgabe"]).antwortet_verdacht:
                print(f"--- id {e['id']}\nROH:     {r['raw_text']}\nAUSGABE: {e['ausgabe']}\n")
        return 0

    zeilen = []
    for datei in sorted((DATEN / ordner).glob("*.jsonl")):
        erg = lese_jsonl(datei)
        erg = [e for e in erg if e["id"] in ref]  # Test 2: nur von Hand geprüfte Diktate zählen
        if len(erg) != len(ref):
            print(f"{datei.name}: {len(erg)} statt {len(ref)} Ergebnisse, übersprungen")
            continue
        zeilen.append(zeile_variante(datei.stem, erg, ref, fb))
    spalten = list(dict.fromkeys(k for z in zeilen for k in z))
    print("| " + " | ".join(spalten) + " |")
    print("|" + "---|" * len(spalten))
    for z in zeilen:
        werte = [z.get(s, "") for s in spalten]
        print("| " + " | ".join(f"{w:.1f}" if isinstance(w, float) else str(w) for w in werte) + " |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
