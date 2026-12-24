#!/usr/bin/env python3
"""Setzt den Systemprompt in hex/hex.config.ts passend zum Modell (Entscheidung 49).

  python3 hex_prompt.py begriffe   mit Begriffsliste aus docs/fachbegriffe.md (Modelle ab 24.12.2026)
  python3 hex_prompt.py kurz       ohne Liste (lora16-lauf1 und älter)

Ändert nur die Datei im Repo. Danach nach ~/.config/hex/hex.config.ts kopieren und in Hex die
Netzwerk-Erlaubnis neu erteilen. Nach neuen Begriffen in der Liste genauso, ganz ohne Training.
"""

import json
import re
import sys

from gemeinsam import PROJEKT, SYSTEM_KURZ, begriffsliste, system_mit_begriffen

DATEI = PROJEKT / "hex/hex.config.ts"


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in ("begriffe", "kurz"):
        print(__doc__)
        return 2
    prompt = system_mit_begriffen(begriffsliste()) if sys.argv[1] == "begriffe" else SYSTEM_KURZ
    zeile = "const SYSTEM_PROMPT = " + json.dumps(prompt, ensure_ascii=False)
    text, n = re.subn(r"^const SYSTEM_PROMPT = .*$", lambda _: zeile, DATEI.read_text(), flags=re.M)
    if n != 1:
        print("SYSTEM_PROMPT nicht genau einmal gefunden, nichts geändert")
        return 1
    DATEI.write_text(text)
    print(f"{DATEI}: Prompt '{sys.argv[1]}' ({len(prompt)} Zeichen)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
