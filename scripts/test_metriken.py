from metriken import bewerte, fachbegriffe_treffer, woerter


def test_woerter_ohne_satzzeichen_und_klein():
    assert woerter("Kannst du das, bitte?") == ["kannst", "du", "das", "bitte"]
    assert woerter("Nimm Python 3.12 und CLAUDE.md") == ["nimm", "python", "3.12", "und", "claude.md"]


def test_gleicher_text_ist_fehlerfrei():
    b = bewerte("ähm kannst du das", "Kannst du das?", "Kannst du das?")
    assert b.fehler == 0 and b.zeichen_richtig == 1 and b.zeichen_ref == 1
    assert not b.antwortet_verdacht


def test_falsches_satzzeichen_zaehlt_nicht_als_wortfehler():
    b = bewerte("x", "Kannst du das?", "Kannst du das.")
    assert b.fehler == 0 and b.zeichen_richtig == 0 and b.zeichen_hyp == 1


def test_drei_fehlende_woerter_am_stueck_sind_zu_viel_geloescht():
    ref = "Füg einen Test hinzu. Ach nee, machen wir doch nicht."
    hyp = "Füg einen Test hinzu."
    b = bewerte(ref, ref, hyp)
    assert b.zu_viel_geloescht == 1


def test_zwei_fehlende_woerter_sind_nicht_zu_viel():
    b = bewerte("x", "Wir brauchen vier gute Beispiele.", "Wir brauchen Beispiele.")
    assert b.zu_viel_geloescht == 0 and b.fehler == 2


def test_antwort_statt_aufraeumen_wird_erkannt():
    roh = "ähm kannst du mir erklären was QLoRA ist"
    hyp = "QLoRA ist ein Verfahren, das ein quantisiertes Basismodell mit kleinen Adaptern trainiert."
    b = bewerte(roh, "Kannst du mir erklären, was QLoRA ist?", hyp)
    assert b.antwortet_verdacht


def test_fachbegriffe_exakte_schreibweise():
    assert fachbegriffe_treffer(["QLoRA", "LoRA"], "Nimm QLoRA statt LoRA.", "Nimm QLoRA statt Lora.") == (1, 2)
