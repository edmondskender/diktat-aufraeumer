"""Qualitätsmaße aus Entscheidung 24. Alles ohne Fremdpakete, damit es überall läuft."""

import re
from dataclasses import dataclass

SATZZEICHEN = ".,?!:;"
WORT = re.compile(r"[\wÄÖÜäöüß][\w\-./+#ÄÖÜäöüß]*[\w+#]|[\wÄÖÜäöüß]")


def woerter(text: str) -> list[str]:
    """Wörter ohne Satzzeichen, klein geschrieben (Grundlage für WER)."""
    return [w.lower() for w in WORT.findall(text)]


def woerter_mit_zeichen(text: str) -> list[tuple[str, str]]:
    """(Wort klein, Satzzeichen direkt danach oder '')."""
    paare = []
    for m in WORT.finditer(text):
        rest = text[m.end():m.end() + 2].lstrip()
        zeichen = rest[0] if rest and rest[0] in SATZZEICHEN else ""
        paare.append((m.group(0).lower(), zeichen))
    return paare


def ausrichten(ref: list[str], hyp: list[str]) -> list[tuple[str, int | None, int | None]]:
    """Levenshtein-Ausrichtung. Liefert Schritte (art, i_ref, j_hyp), art in ok/ersetzt/geloescht/eingefuegt."""
    n, m = len(ref), len(hyp)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        d[i][0] = i
    for j in range(m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            kosten = 0 if ref[i - 1] == hyp[j - 1] else 1
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + kosten)
    schritte = []
    i, j = n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and d[i][j] == d[i - 1][j - 1] + (0 if ref[i - 1] == hyp[j - 1] else 1):
            schritte.append(("ok" if ref[i - 1] == hyp[j - 1] else "ersetzt", i - 1, j - 1))
            i, j = i - 1, j - 1
        elif i > 0 and d[i][j] == d[i - 1][j] + 1:
            schritte.append(("geloescht", i - 1, None))
            i -= 1
        else:
            schritte.append(("eingefuegt", None, j - 1))
            j -= 1
    return schritte[::-1]


@dataclass
class Bewertung:
    fehler: int              # Ersetzungen + Löschungen + Einfügungen (Wörter)
    ref_woerter: int
    zeichen_richtig: int     # Satzzeichen an gleicher Stelle und gleich
    zeichen_ref: int         # Satzzeichen in der Lösung (an ausgerichteten Wörtern)
    zeichen_hyp: int         # Satzzeichen in der Ausgabe (an ausgerichteten Wörtern)
    zu_viel_geloescht: int   # Anzahl Stellen mit 3+ Lösungswörtern am Stück, die fehlen
    neu_anteil: float        # Anteil Ausgabewörter, die im Rohtext nicht vorkommen
    laengen_verhaeltnis: float
    antwortet_verdacht: bool


def bewerte(roh: str, ref: str, hyp: str) -> Bewertung:
    rw, hw = woerter(ref), woerter(hyp)
    schritte = ausrichten(rw, hw)
    fehler = sum(1 for art, _, _ in schritte if art != "ok")

    rz, hz = woerter_mit_zeichen(ref), woerter_mit_zeichen(hyp)
    richtig = z_ref = z_hyp = 0
    for art, i, j in schritte:
        if art == "ok":
            a, b = rz[i][1], hz[j][1]
            z_ref += bool(a)
            z_hyp += bool(b)
            richtig += bool(a) and a == b

    zu_viel, lauf = 0, 0
    for art, _, _ in schritte:
        if art == "geloescht":
            lauf += 1
        elif art != "eingefuegt":
            zu_viel += lauf >= 3
            lauf = 0
    zu_viel += lauf >= 3

    roh_menge = set(woerter(roh))
    neu = sum(1 for w in hw if w not in roh_menge) / len(hw) if hw else 0.0
    verhaeltnis = len(hw) / max(len(woerter(roh)), 1)
    return Bewertung(
        fehler=fehler,
        ref_woerter=len(rw),
        zeichen_richtig=richtig,
        zeichen_ref=z_ref,
        zeichen_hyp=z_hyp,
        zu_viel_geloescht=zu_viel,
        neu_anteil=neu,
        laengen_verhaeltnis=verhaeltnis,
        antwortet_verdacht=neu > 0.30 or verhaeltnis > 1.3,
    )


def fachbegriffe_treffer(begriffe: list[str], ref: str, hyp: str) -> tuple[int, int]:
    """(gefunden, erwartet): Begriffe, die in der Lösung stehen, auch exakt so in der Ausgabe?"""
    erwartet = gefunden = 0
    for b in begriffe:
        muster = re.compile(r"(?<![\w])" + re.escape(b) + r"(?![\w])")
        n = len(muster.findall(ref))
        if n:
            erwartet += n
            gefunden += min(n, len(muster.findall(hyp)))
    return gefunden, erwartet
