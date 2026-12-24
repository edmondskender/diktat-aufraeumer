#!/usr/bin/env python3
"""Gemini schreibt Entwürfe für den zweiten Test (Entscheidungen 18 und 50), nur aus dem Text, ohne Audio.

Bewusst nicht der Lehrer (Codex), damit das von ihm trainierte Modell keinen Vorteil hat.
Ergebnis: data/test2_entwurf.jsonl ({"id", "entwurf"}). Neu startbar.
"""

import json
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

from gemeinsam import DATEN, anweisung_aufraeumen, haenge_an, lese_jsonl, schluessel

MODELL = "gemini-3.8-flash"
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODELL}:generateContent"
ZIEL = DATEN / "test2_entwurf.jsonl"


def frage(system: str, roh: str, key: str) -> str:
    body = {"system_instruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": f"<diktat>\n{roh}\n</diktat>"}]}]}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "x-goog-api-key": key})
    for versuch in range(5):
        try:
            antwort = json.load(urllib.request.urlopen(req, timeout=120))
            teile = antwort["candidates"][0]["content"]["parts"]
            text = "".join(t.get("text", "") for t in teile if not t.get("thought"))
            return text.replace("<diktat>", "").replace("</diktat>", "").strip()
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 503):
                raise SystemExit(f"Gemini: HTTP {e.code}: {e.read().decode(errors='replace')[:300]}")
            time.sleep(5 * 2 ** versuch)
    raise SystemExit("Gemini antwortet nicht, abgebrochen")


def main() -> int:
    key = schluessel("GEMINI_API_KEY")
    system = anweisung_aufraeumen() + "\n\nDas Diktat steht zwischen <diktat> und </diktat>. Gib die Tags nicht aus."
    fertig = {e["id"] for e in lese_jsonl(ZIEL)}
    offen = [d for d in lese_jsonl(DATEN / "test2_roh.jsonl") if d["id"] not in fertig]
    with ThreadPoolExecutor(6) as pool:
        laeuft = {pool.submit(frage, system, d["raw_text"], key): d["id"] for d in offen}
        for nr, f in enumerate(as_completed(laeuft), 1):
            haenge_an(ZIEL, {"id": laeuft[f], "entwurf": f.result(), "modell": MODELL})
            print(f"{nr}/{len(offen)}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
