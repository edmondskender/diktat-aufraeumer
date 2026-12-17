# Diktat-Aufräumer

Ein kleines Sprachmodell auf dem eigenen Laptop räumt diktierte Texte auf, bevor sie im Fenster landen.
Es streicht Füllwörter und Versprecher, setzt Satzzeichen und schreibt Fachbegriffe richtig. Es formuliert
nichts um und beantwortet nie, was man diktiert.

![Ein Diktat vorher und nachher: Füllwort und Selbstkorrektur gestrichen, Zahl, Fachbegriff und Satzzeichen ersetzt](docs/bilder/beispiel.svg)

**Qwen3.5-2B** · feingetunt mit **LoRA** · läuft lokal mit **llama.cpp** · eingebaut in die Diktier-App
[Hex](https://anoma.ly/hex) · **132 ms** pro Diktat

**Inhalt**

- [Die Idee: LoRA](#die-idee-lora): ein Modell anpassen und dabei nur 1,6 % der Zahlen lernen
- [QLoRA](#qlora-wenn-der-grafikspeicher-knapp-ist): weniger Grafikspeicher, dafür mehr Zeit
- [Wie es läuft](#wie-es-läuft): vom Diktat zum sauberen Text, und warum es so schnell ist
- [Ergebnis](#ergebnis): Vergleich mit untrainierten Modellen bis 9B
- [Erkenntnisse](#erkenntnisse): was sich aus dem Projekt mitnehmen lässt
- [Aufbau](#aufbau): was in welchem Ordner liegt

## Die Idee: LoRA

Ein Sprachmodell besteht aus ein paar hundert großen Zahlentabellen (Matrizen). Will man ihm eine neue
Aufgabe beibringen, müsste man eigentlich jede dieser Zahlen nachjustieren: Milliarden Stück, mit viel
Grafikspeicher, und für jede Aufgabe eine eigene Kopie des ganzen Modells.

**LoRA** (Low-Rank Adaptation) lässt das Modell, wie es ist, und lernt nur eine kleine Korrektur dazu.

![Volles Feintuning lernt alle 4,2 Millionen Zahlen einer Matrix; LoRA friert sie ein, lernt nur B und A mit 65.536 Zahlen und berechnet daraus eine Korrektur in voller Größe](docs/bilder/lora.svg)

B mal A ergibt eine Korrektur ΔW, die genauso groß ist wie W. Gelernt und gespeichert werden aber nur
B und A, im Beispiel 65.536 statt 4,2 Millionen Zahlen. Jeder Wert in ΔW ist „Zeile von B mal Spalte
von A“, wie beim Einmaleins: Die 100 Felder der Tabelle ergeben sich aus den 20 Zahlen am Rand.

Der Preis: Die Werte in ΔW sind nicht frei wählbar. Die Breite von B und A (der *Rang r*, hier 16)
begrenzt, in wie viele Richtungen sich das Modell verschieben lässt. Für eine eng umrissene Aufgabe wie
„Diktate aufräumen“ reicht das.

Nach dem Training wird ΔW einmal ausgerechnet und zu W addiert. Das fertige Modell ist so groß und so
schnell wie vorher.

## QLoRA: wenn der Grafikspeicher knapp ist

QLoRA ist LoRA mit einem eingefrorenen Modell in 4 statt 16 Bit pro Zahl. Das spart Speicher, kostet
aber Zeit: Die Grafikkarte kann mit 4-Bit-Zahlen nicht direkt rechnen. Vor jeder Multiplikation werden
die Gewichte einer Schicht zurück in 16 Bit entpackt, benutzt und wieder verworfen, in jedem
Trainingsschritt, für jede Schicht. Hier wurden beide Verfahren mit denselben Daten trainiert:

![LoRA braucht 5,1 GB und 4,5 Minuten, QLoRA 2,7 GB und 14,5 Minuten](docs/bilder/qlora.svg)

Für ein 2B-Modell auf einer großen Server-GPU ist normales LoRA die bessere Wahl: dreimal schneller und
minimal genauer. QLoRA lohnt sich erst, wenn das Modell sonst nicht in den Speicher passt.

## Wie es läuft

![Architektur: Hex schickt jedes Diktat an einen lokalen llama-server; das Modell darin entsteht einmalig aus eigenen Diktaten, einem Lehrermodell und LoRA-Training](docs/bilder/architektur.svg)

**Einmalig:** Ein Lehrermodell (Claude) hat aus eigenen Diktaten und synthetischen im selben Stil
3.197 Paare „roh → sauber“ gemacht. Damit wurde der LoRA-Adapter trainiert (4,5 Minuten), mit dem
Grundmodell verschmolzen und als 2-GB-Datei für llama.cpp exportiert.

**Im Alltag:** Hex erkennt die Sprache und schickt den Rohtext an `llama-server` auf dem Laptop.
Antwortet der Server nicht innerhalb von 1 s, fügt Hex den Rohtext ein.

Schnell genug wird es durch **Lookup-Decoding**. Ein Sprachmodell schreibt normalerweise ein Wort pro
Durchlauf. Beim Aufräumen ist die Ausgabe aber fast eine Kopie des Rohtexts. Also schlägt das Programm
die Wörter vor, die im Rohtext als Nächstes kommen, und das Modell prüft sie alle in einem Durchlauf:

![Ohne Lookup braucht der Beispielsatz 13 Durchläufe, mit Lookup 7, weil das Modell Vorschläge aus dem Rohtext in einem Durchlauf prüft](docs/bilder/lookup.svg)

Das Modell übernimmt nur, was es selbst auch geschrieben hätte. Die Ausgabe bleibt also Wort für Wort
gleich, aber die Zeit halbiert sich.

## Ergebnis

150 echte Diktate, die nie im Training waren, auf der Laptop-GPU (RTX 3080 Ti):

| | WER ↓ | Satzzeichen ↑ | Fachbegriffe ↑ | antwortet ↓ | Zeit (typisch) |
|---|---:|---:|---:|---:|---:|
| Rohtext, unverändert | 6,8 % | 90 % | 65 % | 0 % | – |
| Qwen3.5-2B, untrainiert | 107 % | 81 % | 46 % | 56 % | 323 / 254 ms |
| Qwen3.5-4B, untrainiert | 7,4 % | 92 % | 75 % | 0,7 % | 838 / 471 ms |
| Qwen3.5-9B, untrainiert | 12,2 % | 91 % | 82 % | 2,7 % | 1266 / 636 ms |
| Markierer (streicht nur Wörter, CPU) | 5,2 % | 88 % | 63 % | 0 % | 30 ms |
| **Qwen3.5-2B mit LoRA** | **5,3 %** | **93 %** | **89 %** | **0,7 %** | **250 / 132 ms** |

**WER**: Anteil falscher Wörter, gemessen an der Länge der Lösung. Zusätzlich geschriebene Wörter zählen als
Fehler, darum kann sie über 100 % liegen: Die untrainierte 2B antwortet oft, statt aufzuräumen, und schreibt
dann mehr falsche Wörter, als die Lösung überhaupt hat. **antwortet**: Anteil der Diktate, auf die das Modell
antwortet, statt sie aufzuräumen. **Zeit**: ohne / mit Lookup-Decoding, die Qualität ist mit und ohne
praktisch gleich. Das eigene Modell läuft mit CUDA, die anderen mit Vulkan (das eigene mit Vulkan: 339 / 166
ms). Der Markierer erzeugt keinen Text, Lookup bringt ihm nichts.

Auch lange Diktate bleiben fast immer unter einer halben Sekunde: Mit Lookup sind 143 von 150 nach
höchstens 430 ms fertig. Damit sind alle Ziele erreicht: typisch höchstens 300 ms, lange Diktate unter
0,5 s und nicht schlechter als die 9B. Die Lösungen der Testdiktate sind Entwürfe eines anderen Modells
(Gemini), die niemand von Hand geprüft hat.

## Erkenntnisse

- **Training ändert das Verhalten, nicht das Wissen.** Untrainiert beantwortet die 2B jedes zweite
  Diktat. 4,5 Minuten Training mit 3.000 Beispielen gewöhnen ihr das ab.
- **QLoRA lohnt sich nur, wenn der Speicher knapp ist.** Sonst ist normales LoRA schneller und genauer.
- **Die Zeit steckt im Modell, nicht im Code.** Skript, HTTP und JSON kosten 2–10 ms. Gewonnen wurde
  mit Lookup-Decoding (−50 %) und CUDA statt Vulkan (−20 %).
- **Ein einfacher Markierer kommt erstaunlich weit.** Ein kleines Encoder-Modell, das nur „behalten oder
  streichen“ lernt, ist fast so gut und viermal so schnell. Zahlen und verhörte Fachbegriffe
  kann es aber nicht ersetzen.

## Aufbau

| Ordner | Inhalt |
|---|---|
| [`training/`](training) | LoRA-Training mit TRL und PEFT, Verschmelzen, Export als GGUF für llama.cpp |
| [`scripts/`](scripts) | Trainingspaare vom Lehrermodell, Datensätze bauen, Messen, Server starten, Nachtrainieren |
| [`hex/`](hex) | Hex-Transformation und Hintergrunddienst für `llama-server` |

Der Ablauf passt auf jede ähnliche Aufgabe: Paare vom Lehrermodell erzeugen, LoRA trainieren, als GGUF
exportieren, mit `llama-server` und Lookup-Decoding betreiben. Diktate und Audio sind nie im Repo,
alle Beispiele sind erfunden.
