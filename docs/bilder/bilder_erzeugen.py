# Erzeugt die README-Bilder beispiel.svg, lora.svg, qlora.svg und lookup.svg (Stil: Skill diagram-design, Standardfarben,
# passend zu architektur.svg). Aufruf: python3 docs/bilder/bilder_erzeugen.py
import os

HIER = os.path.dirname(os.path.abspath(__file__))
P = '#f5f5f5'; INK = '#2d3142'; MU = '#4f5d75'; AC = '#bf4520'; SOFT = '#5a6580'
ACT = 'rgba(191,69,32,0.10)'; GRAU = 'rgba(45,49,66,0.07)'; RULE = 'rgba(45,49,66,0.10)'
SANS = "'Geist', system-ui, -apple-system, 'Segoe UI', sans-serif"
MONO = "'Geist Mono', ui-monospace, 'SFMono-Regular', monospace"


def svg(name, w, h, titel, desc, body):
    inhalt = "\n  ".join(body)
    text = f'''<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="{name}-title {name}-desc">
  <title id="{name}-title">{titel}</title>
  <desc id="{name}-desc">{desc}</desc>
  <rect width="{w}" height="{h}" fill="{P}"/>
  {inhalt}
</svg>
'''
    with open(os.path.join(HIER, f"{name}.svg"), "w") as f:
        f.write(text)


def eyebrow(x, y, t, anchor="start", color=SOFT):
    return f'<text x="{x}" y="{y}" fill="{color}" font-size="9" font-family="{MONO}" letter-spacing="0.16em" text-anchor="{anchor}">{t}</text>'


def txt(x, y, t, size=13, color=INK, weight=400, anchor="start", font=SANS, extra=""):
    return f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" font-family="{font}" text-anchor="{anchor}"{extra}>{t}</text>'


def gitter(o, x, y, n_x, n_y, zelle, fill, stroke):
    o.append(f'<rect x="{x}" y="{y}" width="{n_x * zelle}" height="{n_y * zelle}" rx="2" fill="{fill}" stroke="{stroke}" stroke-width="1"/>')
    for i in range(1, n_x):
        o.append(f'<line x1="{x + i * zelle}" y1="{y}" x2="{x + i * zelle}" y2="{y + n_y * zelle}" stroke="{stroke}" stroke-width="0.4" stroke-opacity="0.5"/>')
    for j in range(1, n_y):
        o.append(f'<line x1="{x}" y1="{y + j * zelle}" x2="{x + n_x * zelle}" y2="{y + j * zelle}" stroke="{stroke}" stroke-width="0.4" stroke-opacity="0.5"/>')


# ---------------------------------------------------------------- 1. Beispiel vorher / nachher
def beispiel():
    # (roh, sauber, art, etikett) – art: ok | weg | neu
    paare = [("ähm", "", "weg", "FÜLLWORT"), ("kannst", "Kannst", "ok", ""), ("du", "du", "ok", ""),
             ("die", "die", "ok", ""), ("Datei", "Datei", "ok", ""), ("am", "am", "ok", ""),
             ("Dienstag", "", "weg", "SELBSTKORREKTUR"), ("nein", "", "weg", ""), ("Mittwoch", "Mittwoch", "ok", ""),
             ("um", "um", "ok", ""), ("vierzehn", "14", "neu", "ZAHL"), ("Uhr", "Uhr", "ok", ""),
             ("mit", "mit", "ok", ""), ("Kulora", "QLoRA", "neu", "FACHBEGRIFF"), ("testen", "testen?", "neu", "SATZZEICHEN")]
    o = []
    X0, Y_ETI, Y_ROH, Y_SAU, H = 112, 48, 60, 124, 32
    ende = [0, 0]  # rechter Rand des letzten Etiketts je Ebene
    o.append(eyebrow(24, Y_ROH + 20, "ROH"))
    o.append(eyebrow(24, Y_SAU + 20, "SAUBER"))
    x = X0
    for roh, sauber, art, eti in paare:
        w = max(len(roh), len(sauber)) * 7.6 + 16
        w = round(w / 4) * 4
        if art == "weg":
            o.append(f'<rect x="{x}" y="{Y_ROH}" width="{w}" height="{H}" rx="4" fill="{GRAU}"/>')
            o.append(txt(x + w / 2, Y_ROH + 21, roh, color=SOFT, anchor="middle"))
            o.append(f'<line x1="{x + 6}" y1="{Y_ROH + 16}" x2="{x + w - 6}" y2="{Y_ROH + 16}" stroke="{SOFT}" stroke-width="1"/>')
        else:
            fill = ACT if art == "neu" else "#ffffff"
            stroke = AC if art == "neu" else "rgba(45,49,66,0.25)"
            o.append(f'<rect x="{x}" y="{Y_ROH}" width="{w}" height="{H}" rx="4" fill="#ffffff" stroke="rgba(45,49,66,0.25)" stroke-width="1"/>')
            o.append(txt(x + w / 2, Y_ROH + 21, roh, anchor="middle"))
            o.append(f'<line x1="{x + w / 2}" y1="{Y_ROH + H + 4}" x2="{x + w / 2}" y2="{Y_SAU - 4}" stroke="{AC if art == "neu" else "rgba(45,49,66,0.25)"}" stroke-width="1" stroke-dasharray="{"" if art == "neu" else "2,3"}"/>')
            o.append(f'<rect x="{x}" y="{Y_SAU}" width="{w}" height="{H}" rx="4" fill="{fill}" stroke="{stroke}" stroke-width="1"/>')
            o.append(txt(x + w / 2, Y_SAU + 21, sauber, anchor="middle", weight=600 if art == "neu" else 400,
                         color=AC if art == "neu" else INK))
        if eti:
            ebene = 0 if x > ende[0] + 8 else 1
            o.append(eyebrow(x + 2, Y_ETI - ebene * 16, eti, color=AC if art == "neu" else SOFT))
            ende[ebene] = x + 2 + len(eti) * 9 * 0.62 + len(eti) * 1.4
        x += w + 8
    o.append(txt(X0, 188, "Gestrichen: Füllwörter und zurückgenommene Wörter.  Ersetzt: Zahlen, verhörte Fachbegriffe, Satzzeichen.  Sonst: Wort für Wort gleich.",
                 size=11, color=MU))
    o.append(txt(X0, 206, "Erfundenes Beispiel.", size=11, color=SOFT, extra=' font-style="italic"'))
    breite = max(960, int(x + 16), int(max(ende) + 24))
    svg("beispiel", breite, 224, "Diktat vorher und nachher",
        "Ein erfundenes Diktat: Füllwort und Selbstkorrektur werden gestrichen, Zahl, Fachbegriff und Satzzeichen ersetzt, alle anderen Wörter bleiben.", o)


# ---------------------------------------------------------------- 2. LoRA
def lora():
    o = []
    Z, N = 16, 10  # 10 × 10 Zellen à 16 px stehen für 2048 × 2048 Zahlen
    GS = "rgba(45,49,66,0.35)"
    o.append(f"""<defs>
    <pattern id="lora-schraffur" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <rect width="6" height="6" fill="rgba(191,69,32,0.04)"/><line x1="0" y1="0" x2="0" y2="6" stroke="{AC}" stroke-width="1" stroke-opacity="0.35"/>
    </pattern>
    <marker id="lora-pfeil" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{AC}"/></marker>
  </defs>""")
    # Zonen
    for x, w, tt in [(24, 304, "VOLLES FEINTUNING"), (352, 584, "LORA")]:
        o.append(f'<rect x="{x}" y="24" width="{w}" height="508" rx="8" fill="rgba(45,49,66,0.02)" stroke="{RULE}" stroke-width="0.8"/>')
        o.append(eyebrow(x + 16, 46, tt))

    def kopf(cx, name, dims, farbe=INK):
        o.append(txt(cx, 76, name, size=13, weight=600, anchor="middle", color=farbe))
        o.append(txt(cx, 92, dims, size=11, color=MU, anchor="middle", font=MONO))

    # links: W, alles wird trainiert
    kopf(176, "W · wird trainiert", "2048 × 2048")
    gitter(o, 96, 104, N, N, Z, ACT, AC)
    o.append(txt(176, 290, "4.194.304 Zahlen gelernt", size=12, color=AC, weight=600, anchor="middle", font=MONO))
    o.append(txt(176, 310, "pro Matrix – und das für", size=11, color=MU, anchor="middle"))
    o.append(txt(176, 326, "ein paar hundert Matrizen", size=11, color=MU, anchor="middle"))

    # rechts oben: W + ΔW
    kopf(456, "W · eingefroren", "2048 × 2048")
    gitter(o, 376, 104, N, N, Z, GRAU, GS)
    o.append(txt(456, 290, "0 Zahlen gelernt", size=12, color=MU, weight=600, anchor="middle", font=MONO))
    o.append(txt(560, 192, "+", size=28, color=MU, anchor="middle"))
    kopf(664, "Korrektur ΔW = B × A", "2048 × 2048 · berechnet")
    o.append(f'<rect x="584" y="104" width="{N * Z}" height="{N * Z}" rx="2" fill="url(#lora-schraffur)" stroke="{AC}" stroke-width="1" stroke-dasharray="4,3"/>')
    o.append(txt(776, 168, "so groß wie W,", size=11, color=MU))
    o.append(txt(776, 184, "aber nicht gespeichert:", size=11, color=MU))
    o.append(txt(776, 200, "jeder Wert = Zeile von B", size=11, color=MU))
    o.append(txt(776, 216, "mal Spalte von A", size=11, color=MU))

    # Pfeil von B × A nach oben zu ΔW (vor den Kästen)
    o.append(f'<line x1="720" y1="352" x2="720" y2="272" stroke="{AC}" stroke-width="1.2" marker-end="url(#lora-pfeil)"/>')
    o.append(f'<rect x="728" y="306" width="48" height="12" rx="2" fill="{P}"/>')
    o.append(eyebrow(732, 315, "ERGIBT", color=AC))

    # rechts unten: B × A, nur das wird gelernt
    gitter(o, 584, 352, 1, N, Z, ACT, AC)  # B: 2048 × 16
    o.append(txt(620, 372, "×", size=20, color=MU, anchor="middle"))
    gitter(o, 640, 352, N, 1, Z, ACT, AC)  # A: 16 × 2048
    o.append(txt(560, 436, "B", size=13, weight=600, anchor="end"))
    o.append(txt(560, 452, "2048 × 16", size=11, color=MU, anchor="end", font=MONO))
    o.append(txt(720, 388, "A · 16 × 2048", size=11, color=MU, anchor="middle", font=MONO))
    o.append(txt(640, 428, "nur B und A werden gelernt:", size=13, weight=600))
    o.append(txt(640, 448, "32.768 + 32.768 = 65.536 Zahlen", size=12, color=AC, weight=600, font=MONO))
    o.append(txt(640, 466, "= 1,6 % von W", size=12, color=AC, weight=600, font=MONO))
    o.append(txt(640, 490, "Rang r = 16 begrenzt, wie frei ΔW ist:", size=11, color=SOFT))
    o.append(txt(640, 506, "genug für eine eng umrissene Aufgabe.", size=11, color=SOFT))
    o.append(txt(376, 490, "Nach dem Training wird ΔW einmal", size=11, color=SOFT))
    o.append(txt(376, 506, "ausgerechnet und zu W addiert.", size=11, color=SOFT))

    # Legende
    L = 556
    o.append(f'<line x1="24" y1="{L}" x2="936" y2="{L}" stroke="{RULE}" stroke-width="0.8"/>')
    o.append(eyebrow(24, L + 18, "LEGENDE"))
    o.append(f'<rect x="112" y="{L + 9}" width="14" height="10" rx="2" fill="{ACT}" stroke="{AC}"/>')
    o.append(txt(132, L + 18, "wird gelernt und gespeichert", size=11, color=MU))
    o.append(f'<rect x="312" y="{L + 9}" width="14" height="10" rx="2" fill="url(#lora-schraffur)" stroke="{AC}" stroke-dasharray="3,2"/>')
    o.append(txt(332, L + 18, "daraus berechnet", size=11, color=MU))
    o.append(f'<rect x="448" y="{L + 9}" width="14" height="10" rx="2" fill="{GRAU}" stroke="{GS}"/>')
    o.append(txt(468, L + 18, "eingefroren", size=11, color=MU))
    o.append(txt(936, L + 18, "2048 × 2048 als Beispielgröße; Breite von A und B übertrieben", size=11, color=SOFT, anchor="end"))
    svg("lora", 960, 584, "Volles Feintuning gegen LoRA",
        "Beim vollen Feintuning werden alle 4,2 Millionen Zahlen einer 2048-mal-2048-Matrix gelernt; bei LoRA bleibt sie eingefroren, gelernt werden nur B und A mit 65.536 Zahlen, und ihr Produkt ergibt eine Korrektur in voller Größe.", o)


# ---------------------------------------------------------------- 3. QLoRA
def qlora():
    o = []
    zeilen = [("LoRA", "Grundmodell in 16 Bit", 16, 5.1, 4.5), ("QLoRA", "Grundmodell in 4 Bit", 4, 2.7, 14.5)]
    # Spaltenköpfe
    o.append(eyebrow(24, 40, "VERFAHREN"))
    o.append(eyebrow(168, 40, "EINE ZAHL IM GRUNDMODELL"))
    o.append(eyebrow(448, 40, "GRAFIKSPEICHER · GEMESSEN"))
    o.append(eyebrow(704, 40, "TRAININGSZEIT · GEMESSEN"))
    o.append(f'<line x1="24" y1="52" x2="936" y2="52" stroke="{RULE}" stroke-width="0.8"/>')
    for i, (name, sub, bits, gb, minuten) in enumerate(zeilen):
        y = 76 + i * 88
        o.append(txt(24, y + 18, name, size=15, weight=600))
        o.append(txt(24, y + 36, sub, size=11, color=MU))
        # Bits als Kästchen
        for b in range(bits):
            o.append(f'<rect x="{168 + b * 14}" y="{y + 6}" width="12" height="24" rx="2" fill="{GRAU}" stroke="rgba(45,49,66,0.35)" stroke-width="0.8"/>')
        o.append(txt(168, y + 50, f"{bits} Bit pro Zahl · eingefroren", size=11, color=MU, font=MONO))
        # Speicher (Skala: 6 GB = 220 px)
        w = round(gb / 6 * 220)
        fokus = name == "QLoRA"
        o.append(f'<rect x="448" y="{y + 6}" width="{w}" height="24" rx="3" fill="{ACT if fokus else GRAU}" stroke="{AC if fokus else "rgba(45,49,66,0.35)"}" stroke-width="1"/>')
        o.append(txt(448 + w + 8, y + 23, f"{gb:.1f} GB".replace(".", ","), size=13, weight=600, color=AC if fokus else INK))
        # Zeit (Skala: 16 min = 176 px)
        w = round(minuten / 16 * 176)
        o.append(f'<rect x="704" y="{y + 6}" width="{w}" height="24" rx="3" fill="{GRAU}" stroke="rgba(45,49,66,0.35)" stroke-width="1"/>')
        o.append(txt(704 + w + 8, y + 23, f"{minuten:.1f} min".replace(".", ","), size=13, weight=600))
    o.append(f'<line x1="24" y1="236" x2="936" y2="236" stroke="{RULE}" stroke-width="0.8"/>')
    o.append(txt(24, 260, "QLoRA speichert das eingefrorene Grundmodell mit 4 statt 16 Bit pro Zahl: knapp halber Grafikspeicher beim Training.", size=12, color=INK))
    o.append(txt(24, 280, "Dafür wird vor jeder Multiplikation eine Schicht zurück in 16 Bit entpackt: dreimal so lange.", size=12, color=INK))
    o.append(txt(24, 300, "Bei einem 2B-Modell auf einer 48-GB-Karte lohnt sich das nicht.", size=12, color=INK))
    o.append(txt(24, 328, "Beide Läufe: Qwen3.5-2B, gleiche Daten, 2 Epochen, LoRA-Adapter selbst immer in 16 Bit. Gemessen auf einer RTX 6000 Ada (48 GB).", size=11, color=SOFT))
    svg("qlora", 960, 348, "LoRA gegen QLoRA",
        "QLoRA speichert das eingefrorene Grundmodell mit 4 statt 16 Bit und braucht beim Training 2,7 statt 5,1 GB Grafikspeicher, aber 14,5 statt 4,5 Minuten.", o)



# ---------------------------------------------------------------- 4. Lookup-Decoding
def lookup():
    o = []
    BLAU = '#2e5aa8'; BLAUT = 'rgba(46,90,168,0.10)'
    X0 = 136
    roh = "ähm kannst du die Datei am Dienstag nein Mittwoch um vierzehn Uhr mit Kulora testen".split()
    # Ausgabe: (Wort, Durchlauf, Herkunft, abgelehnter Vorschlag)  Herkunft: eigen | rohtext
    aus = [("Kannst", 1, "eigen", ""), ("du", 2, "rohtext", ""), ("die", 2, "rohtext", ""), ("Datei", 2, "rohtext", ""),
           ("am", 2, "rohtext", ""), ("Mittwoch", 2, "eigen", "Dienstag"), ("um", 3, "rohtext", ""),
           ("14", 3, "eigen", "vierzehn"), ("Uhr", 4, "eigen", ""), ("mit", 5, "rohtext", ""),
           ("QLoRA", 5, "eigen", "Kulora"), ("testen", 6, "eigen", ""), ("?", 7, "eigen", "")]
    # Rohtext-Zeile
    o.append(eyebrow(24, 50, "ROHTEXT"))
    x = X0
    for w in roh:
        b = round((len(w) * 6.8 + 12) / 4) * 4
        o.append(f'<rect x="{x}" y="34" width="{b}" height="24" rx="4" fill="{GRAU}"/>')
        o.append(txt(x + b / 2, 50, w, size=12, color=MU, anchor="middle"))
        x += b + 6
    o.append(txt(X0, 78, "liegt beim Aufräumen schon vor – das Modell schreibt ihn größtenteils ab", size=11, color=SOFT))
    # gemeinsame x-Positionen der Ausgabewörter
    pos = []
    x = X0
    for w, *_ in aus:
        b = max(round((len(w) * 7.6 + 16) / 4) * 4, 28)
        pos.append((x, b)); x += b + 8
    rechts = x + 16

    def zeile(y, titel, gruppen, faerben):
        o.append(eyebrow(24, y + 20, titel))
        for (w, d, her, weg), (x, b) in zip(aus, pos):
            if faerben and her == "rohtext":
                fill, stroke, farbe = BLAUT, BLAU, BLAU
            else:
                fill, stroke, farbe = "#ffffff", "rgba(45,49,66,0.35)", INK
            o.append(f'<rect x="{x}" y="{y}" width="{b}" height="30" rx="4" fill="{fill}" stroke="{stroke}" stroke-width="1"/>')
            o.append(txt(x + b / 2, y + 20, w, color=farbe, anchor="middle", weight=600 if faerben and her == "eigen" else 400))
            if faerben and weg:
                o.append(txt(x + b / 2, y - 8, weg, size=11, color=SOFT, anchor="middle"))
                lw = len(weg) * 6.2
                o.append(f'<line x1="{x + b / 2 - lw / 2}" y1="{y - 12}" x2="{x + b / 2 + lw / 2}" y2="{y - 12}" stroke="{SOFT}" stroke-width="1"/>')
        # Klammern je Durchlauf
        for nr in sorted(set(gruppen)):
            idx = [i for i, g in enumerate(gruppen) if g == nr]
            x1 = pos[idx[0]][0] + 2; x2 = pos[idx[-1]][0] + pos[idx[-1]][1] - 2
            yb = y + 38
            o.append(f'<path d="M {x1},{yb} V {yb + 6} H {x2} V {yb}" fill="none" stroke="{AC}" stroke-width="1.2"/>')
            o.append(txt((x1 + x2) / 2, yb + 22, str(nr), size=11, color=AC, anchor="middle", font=MONO, weight=600))
        n = len(set(gruppen))
        o.append(txt(rechts, y + 20, f"{n} Durchläufe", size=15, weight=600, color=AC))

    zeile(112, "OHNE LOOKUP", list(range(1, len(aus) + 1)), False)
    zeile(236, "MIT LOOKUP", [d for _, d, _, _ in aus], True)
    # Erklärung
    o.append(f'<line x1="24" y1="324" x2="936" y2="324" stroke="{RULE}" stroke-width="0.8"/>')
    zeilen = [
        "Ohne Lookup: Jeder Durchlauf durch das Modell erzeugt genau ein Wort.",
        "Mit Lookup: Das Programm sucht das zuletzt geschriebene Wort im Rohtext und schlägt die Wörter vor, die dort folgen.",
        "Das Modell prüft alle Vorschläge in einem Durchlauf, übernimmt sie bis zur ersten Abweichung und setzt dort sein eigenes Wort.",
        "Ein Durchlauf kostet fast gleich viel Zeit, ob er 1 oder 5 Wörter prüft: Die meiste Zeit geht ins Laden der Gewichte.",
        "Darum: halb so viele Durchläufe, halb so viel Zeit – und Wort für Wort dieselbe Ausgabe.",
    ]
    for i, z in enumerate(zeilen):
        o.append(txt(24, 348 + i * 20, z, size=12, color=INK if i < 4 else AC, weight=400 if i < 4 else 600))
    # Legende
    L = 460
    o.append(f'<line x1="24" y1="{L}" x2="936" y2="{L}" stroke="{RULE}" stroke-width="0.8"/>')
    o.append(eyebrow(24, L + 18, "LEGENDE"))
    o.append(f'<rect x="112" y="{L + 9}" width="14" height="10" rx="2" fill="{BLAUT}" stroke="{BLAU}"/>')
    o.append(txt(132, L + 18, "aus dem Rohtext vorgeschlagen, bestätigt", size=11, color=MU))
    o.append(f'<rect x="372" y="{L + 9}" width="14" height="10" rx="2" fill="#ffffff" stroke="rgba(45,49,66,0.35)"/>')
    o.append(txt(392, L + 18, "vom Modell selbst erzeugt", size=11, color=MU))
    o.append(txt(560, L + 18, "durchgestrichen: Vorschlag abgelehnt", size=11, color=MU))
    o.append(txt(936, L + 18, "vereinfacht: Wörter statt Tokens", size=11, color=SOFT, anchor="end"))
    svg("lookup", max(960, int(rechts + 120)), 488, "Lookup-Decoding",
        "Ohne Lookup braucht der Beispielsatz 13 Durchläufe durch das Modell, mit Lookup 7, weil das Modell aus dem Rohtext vorgeschlagene Wörter in einem Durchlauf prüft und übernimmt.", o)


beispiel(); lora(); qlora(); lookup()
print("beispiel.svg, lora.svg, qlora.svg, lookup.svg geschrieben")
