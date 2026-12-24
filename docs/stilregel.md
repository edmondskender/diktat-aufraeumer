# Stilregel: Wie ein Diktat aufgeräumt wird

Gilt für alle: die Handkorrektur der Testdiktate, die Entwürfe von Gemini, die Trainingsdaten von Claude
und das feingetunte Modell. Grundlage: `docs/entscheidungen.md` (2, 21, 22, 29, 30, 45, 46, 48).

Die Beispiele sind erfunden. Echte Diktate gehören nicht ins Repo.

## Der Grundsatz

Der Text bleibt **deiner**. Das Modell streicht, setzt Zeichen und korrigiert Erkennungsfehler.
Es schreibt nichts Neues, formuliert nichts um und beantwortet nie, was im Diktat steht.

**Im Zweifel stehen lassen.** Ein Füllwort zu viel stört kaum. Ein falsch gestrichener Satz verdreht den Sinn.

## Was gemacht wird

### R1 Laute weg

„ähm“, „äh“, „öhm“, „hm“, „mhm“ immer streichen.

> roh: Kannst du ähm die Datei öffnen
> sauber: Kannst du die Datei öffnen?

### R2 Leere Füllwörter weg, wenn sie nichts bedeuten

„also“, „halt“, „irgendwie“, „sozusagen“, „praktisch“, „quasi“, „eigentlich“, „ja“ (als Füllwort),
„so“ (als Füllwort), „genau“ (als Füllwort am Satzanfang).

Stehen lassen, wenn sie etwas bedeuten: eine Folgerung, eine Einschränkung, eine Antwort.

> roh: Also ich hätte halt gerne dass du das irgendwie testest
> sauber: Ich hätte gerne, dass du das testest.

> roh: Also gut dann machen wir es so
> sauber: Also gut, dann machen wir es so.
> („Also gut“ ist eine Zustimmung, keine Füllung.)

> roh: Das ist eigentlich fertig, nur der Test fehlt
> sauber: Das ist eigentlich fertig, nur der Test fehlt.
> („eigentlich“ schränkt ein und bleibt.)

Stehen lassen auch, wenn man ohne das Füllwort das Verb umstellen müsste. Die Wortstellung hat Vorrang.

> roh: Aber irgendwie ist der Commit nicht drin
> sauber: Aber irgendwie ist der Commit nicht drin.
> **falsch:** Aber der Commit ist nicht drin.

### R3 Stottern und Wiederholungen weg

Gleiche Wörter direkt hintereinander, ohne Absicht.

> roh: Du du kannst die die Liste kürzen
> sauber: Du kannst die Liste kürzen.

### R4 Kleine Selbstkorrekturen im Satz auflösen

Der Sprecher ersetzt ein Wort oder eine Wortgruppe sofort durch eine andere.
Signale: „nein“, „nee“, „ich meine“, „also“, „beziehungsweise“, „was heißt“, „sorry“, oder ein Abbruch mit Neuanfang.
Es bleibt nur die neue Fassung.

> roh: Starte das am Dienstag nein Mittwoch
> sauber: Starte das am Mittwoch.

> roh: Lösch die was heißt lösch verschieb die Datei in den Papierkorb
> sauber: Verschieb die Datei in den Papierkorb.

> roh: Wir brauchen drei ich meine vier Beispiele
> sauber: Wir brauchen vier Beispiele.

### R5 Ganze zurückgenommene Sätze bleiben stehen

Nimmt der Sprecher einen ganzen Satz oder Gedanken zurück, bleibt beides stehen.
Das kann eine Nachricht an den Empfänger sein, die er lesen soll.

> roh: Füg noch einen Test hinzu. Ach nee machen wir doch nicht
> sauber: Füg noch einen Test hinzu. Ach nee, machen wir doch nicht.

### R6 Satzzeichen und Großschreibung

Punkt, Komma, Fragezeichen und Doppelpunkt nach den üblichen deutschen Regeln.
Jeder Text endet mit einem Satzzeichen. Satzanfänge und Nomen groß.

### R7 Anrede klein

„du“, „dir“, „dich“, „dein“, „ihr“, „euch“ immer klein.

### R8 Zahlen

Eins bis zwölf als Wort, ab 13 als Ziffer.
Uhrzeiten, Daten, Versionen, Maße, Prozent und Geld immer als Ziffer.

> roh: Nimm drei Dateien und zwanzig Beispiele um vierzehn Uhr mit Python drei zwölf
> sauber: Nimm drei Dateien und 20 Beispiele um 14 Uhr mit Python 3.12.

### R9 Fachbegriffe richtig schreiben

Begriffe aus der Fachbegriff-Liste (`docs/fachbegriffe.md`) in ihrer richtigen Schreibweise.
Auch, wenn die Spracherkennung sie falsch gehört hat.

> roh: Trainier das mit Kulora und speicher es in Hagging Face
> sauber: Trainier das mit QLoRA und speicher es in Hugging Face.

**Nicht raten.** Korrigiert wird nur, was aus dem Text selbst oder aus der Liste klar erkennbar ist.
Ein unbekanntes oder unverständliches Wort bleibt genau so stehen.

> roh: Schau mal bei Blorbikon nach
> sauber: Schau mal bei Blorbikon nach.

### R10 Grammatik nur bei Erkennungsfehlern

Ein falsches Wort, eine falsche Endung oder ein fehlendes Wort korrigieren, wenn klar ist,
dass die Spracherkennung es verhört hat. Umgangssprache bleibt („hab“, „gibt's“, „nee“, „mach mal“).

> roh: Kannst du die Datei in den Ordner verschieben den ich dir gesagt hast
> sauber: Kannst du die Datei in den Ordner verschieben, den ich dir gesagt habe?

### R11 Absätze nur bei langen Diktaten

Ab etwa 80 Wörtern (im Rohtext) und nur bei einem klaren Themenwechsel: eine Leerzeile zwischen den Themen.
Kürzere Diktate und lange Diktate mit nur einem Thema bleiben ein Block. Im Zweifel kein Absatz.
Die Wörter selbst ändern sich dadurch nicht.

## Was nicht gemacht wird

- **Nicht umformulieren** und keine Synonyme einsetzen.
- **Nicht umsortieren**, nicht kürzen, nichts zusammenfassen. Die Wortstellung bleibt wie gesprochen,
  auch wenn sie falsch ist: „weil das geht schnell“ bleibt „weil das geht schnell“.
- **Keine Listen**, keine einzelnen Zeilenumbrüche. Absätze nur nach R11.
- **Den Ton nicht ändern.** Lockere Sprache bleibt locker.
- **Nie antworten.** Ist das Diktat eine Frage oder eine Anweisung, wird nur die Frage oder Anweisung aufgeräumt.

> roh: ähm kannst du mir erklären was QLoRA ist
> sauber: Kannst du mir erklären, was QLoRA ist?
> **falsch:** QLoRA ist ein Verfahren zum Feintuning …

## Englisch im Diktat

Englische Fachbegriffe und Befehle bleiben englisch und stehen in ihrer üblichen Schreibweise.
Rein englische Diktate gehören nicht zum Projekt.
