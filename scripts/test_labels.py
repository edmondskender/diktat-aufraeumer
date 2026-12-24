from codex_labels import verb_umgestellt
from strittig import nur_fuellwoerter


def test_verb_nach_gestrichenem_fuellwort():
    assert verb_umgestellt("Aber irgendwie ist der Commit nicht drin", "Aber der Commit ist nicht drin.") == ["ist"]
    assert verb_umgestellt("und irgendwie äh startet der nicht", "und der startet nicht") == ["startet"]


def test_erlaubte_aenderungen():
    assert not verb_umgestellt("Aber irgendwie ist der Commit nicht drin", "Aber irgendwie ist der Commit nicht drin.")
    assert not verb_umgestellt("ich fahre am Freitag nach Hamburg also nein Samstag", "Ich fahre am Samstag nach Hamburg.")
    assert not verb_umgestellt("Also ich glaube der ist der beste", "Ich glaube, der ist der Beste.")


def test_nur_fuellwoerter():
    assert nur_fuellwoerter("Also können wir das?", "Können wir das?")
    assert not nur_fuellwoerter("Das ist nicht gut.", "Das ist gut.")
