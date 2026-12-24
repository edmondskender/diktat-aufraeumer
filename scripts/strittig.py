"""Vergleicht die zwei Codex-Durchgänge pro echtem Diktat und findet strittige Fälle (Entscheidung 54).

  python3 strittig.py     druckt nur Zahlen, keine Diktattexte
"""

from claude_trainingsdaten import trainingsdiktate, verdacht
from codex_labels import FUELL, verschoben
from gemeinsam import DATEN, lese_jsonl
from metriken import ausrichten, woerter

HOECHSTENS = 40  # etwa 20 Minuten


def abstand(a: str, b: str) -> int:
    return sum(art != "ok" for art, _, _ in ausrichten(woerter(a), woerter(b)))


def nur_fuellwoerter(a: str, b: str) -> bool:
    """Unterscheiden sich die Fassungen nur darin, ob leere Füllwörter (R2) stehen bleiben?"""
    wa, wb = woerter(a), woerter(b)
    return all(art == "ok" or (art == "geloescht" and wa[i] in FUELL) or (art == "eingefuegt" and wb[j] in FUELL)
               for art, i, j in ausrichten(wa, wb))


def flach(text: str) -> str:
    """Absätze zählen bei der Verdachtsprüfung nicht als „mehrzeilig“."""
    return text.replace("\n\n", " ")


def paare() -> dict[int, dict]:
    roh = {d["id"]: d["raw_text"].strip() for d in trainingsdiktate()}
    faelle: dict[int, dict] = {}
    for e in lese_jsonl(DATEN / "codex_labels.jsonl"):
        if e["art"] == "echt" and e["nr"] in roh:
            f = faelle.setdefault(e["nr"], {"id": e["nr"], "roh": roh[e["nr"]], "unklar": []})
            f["ab"[e["durchgang"] - 1]] = e["sauber"]
            f["unklar"] += [u for u in e["unklar"] if u not in f["unklar"]]
    return {i: f for i, f in faelle.items() if "a" in f and "b" in f}


def aufteilen() -> tuple[list[dict], list[dict]]:
    """(einig, strittig). Strittig nach Größe des Widerspruchs sortiert, der größte zuerst.

    Einig heißt: gleiche Wörter in beiden Durchgängen, nichts verschoben, kein Verdacht. Unterschiede nur bei
    Satzzeichen oder Absätzen sind kein Streitfall, dann gilt Durchgang 1. Geht es nur um Füllwörter, gilt die
    Fassung, die mehr stehen lässt (Grundsatz der Stilregel: im Zweifel stehen lassen).
    """
    einig, strittig = [], []
    for f in paare().values():
        gruende = []
        if abstand(f["a"], f["b"]) and nur_fuellwoerter(f["a"], f["b"]):
            if len(woerter(f["b"])) > len(woerter(f["a"])):
                f["a"], f["b"] = f["b"], f["a"]
            f["b"] = f["a"]
        if n := abstand(f["a"], f["b"]):
            gruende.append(f"{n} Wörter verschieden")
        for name in "ab":
            if v := verschoben(f["roh"], f[name]):
                gruende.append(f"{name.upper()}: verschoben ({', '.join(v)})")
            if v := verdacht(f["roh"], flach(f[name])):
                gruende.append(f"{name.upper()}: {v}")
        f |= {"gruende": gruende, "gewicht": n + 2 * (len(gruende) - bool(n))}
        (strittig if gruende else einig).append(f)
    # Sehr lange Diktate zuletzt: ihre Prüfung kostet mehr Zeit als viele kurze zusammen.
    strittig.sort(key=lambda f: (len(f["roh"].split()) > 300, -f["gewicht"], f["id"]))
    return einig, strittig


if __name__ == "__main__":
    einig, strittig = aufteilen()
    print(f"einig {len(einig)}, strittig {len(strittig)}, davon zur Prüfung {min(len(strittig), HOECHSTENS)}")
    print("unklare Wörter:", sum(bool(f["unklar"]) for f in einig + strittig))
