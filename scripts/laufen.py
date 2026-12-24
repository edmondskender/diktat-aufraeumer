#!/usr/bin/env python3
"""Lässt eine Variante alle Testdiktate aufräumen und misst die Zeit (Entscheidungen 32, 36).

Beispiele:
  python3 laufen.py --variante roh --modus roh
  python3 laufen.py --variante qwen35-2b-untrainiert --prompt voll
  python3 laufen.py --variante qwen35-2b-lookup --prompt voll

Im Modus `server` spricht das Skript mit einem laufenden llama-server (scripts/server.sh).
Jedes Diktat läuft --wiederholungen Mal; gespeichert werden Ausgabe und alle Zeiten.
Ergebnis: data/ergebnisse/<variante>.jsonl
"""

import argparse
import json
import statistics
import sys
import time
import urllib.request

from gemeinsam import SYSTEM_KURZ, DATEN, anweisung_aufraeumen, begriffsliste, lese_jsonl, system_mit_begriffen


def cache_zuruecksetzen(url: str, system: str) -> None:
    """Lässt im Cache nur den Systemprompt stehen, wie im Alltag bei einem neuen Diktat.

    Ohne das würde die 2. und 3. Wiederholung das ganze Diktat aus dem Cache holen und zu schnell wirken.
    """
    frage_server(url, system, "x", max_tokens=1)


def frage_server(url: str, system: str, text: str, max_tokens: int | None = None) -> tuple[str, dict, float]:
    body = {
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": text}],
        "temperature": 0,
        "max_tokens": max_tokens or 3 * len(text.split()) + 64,  # Notbremse gegen Endlos-Antworten
        "cache_prompt": True,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    req = urllib.request.Request(
        url + "/v1/chat/completions", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}
    )
    start = time.perf_counter()
    antwort = json.load(urllib.request.urlopen(req, timeout=120))
    gesamt_ms = (time.perf_counter() - start) * 1000
    ausgabe = antwort["choices"][0]["message"]["content"].strip()
    return ausgabe, antwort.get("timings", {}), gesamt_ms


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--variante", required=True)
    p.add_argument("--modus", choices=["roh", "server"], default="server")
    p.add_argument("--prompt", choices=["voll", "kurz", "begriffe"], default="voll",
                   help="kurz = bis lora16-lauf1, begriffe = mit Begriffsliste (Entscheidung 49)")
    p.add_argument("--url", default="http://127.0.0.1:8080")
    p.add_argument("--wiederholungen", type=int, default=3)
    p.add_argument("--test", choices=["1", "2"], default="1", help="1 = alte 150, 2 = neue 50 mit Audio")
    a = p.parse_args()

    diktate = lese_jsonl(DATEN / ("test_roh.jsonl" if a.test == "1" else "test2_roh.jsonl"))
    ziel_ordner = DATEN / ("ergebnisse" if a.test == "1" else "ergebnisse2")
    ziel_ordner.mkdir(exist_ok=True)
    ziel = ziel_ordner / f"{a.variante}.jsonl"
    if ziel.exists():
        print(f"{ziel} gibt es schon. Erst umbenennen, wenn neu gemessen werden soll.")
        return 1
    system = {"voll": anweisung_aufraeumen(), "kurz": SYSTEM_KURZ,
              "begriffe": system_mit_begriffen(begriffsliste())}[a.prompt]

    if a.modus == "server":
        frage_server(a.url, system, "ähm Test")  # Aufwärmen, füllt den Prompt-Cache

    with ziel.open("w") as f:
        for nr, d in enumerate(diktate, 1):
            if a.modus == "roh":
                eintrag = {"id": d["id"], "ausgabe": d["raw_text"], "laeufe": []}
            else:
                laeufe, ausgaben = [], []
                for _ in range(a.wiederholungen):
                    cache_zuruecksetzen(a.url, system)
                    ausgabe, t, gesamt = frage_server(a.url, system, d["raw_text"])
                    ausgaben.append(ausgabe)
                    modell_ms = t.get("prompt_ms", 0) + t.get("predicted_ms", 0)
                    laeufe.append({
                        "gesamt_ms": round(gesamt, 1),
                        "modell_ms": round(modell_ms, 1),
                        "drumherum_ms": round(gesamt - modell_ms, 1),
                        "prompt_n": t.get("prompt_n"),
                        "erzeugt_n": t.get("predicted_n"),
                        "tok_pro_s": t.get("predicted_per_second"),
                        "draft_n": t.get("draft_n"),
                        "draft_akzeptiert": t.get("draft_n_accepted"),
                    })
                eintrag = {"id": d["id"], "ausgabe": ausgaben[0], "laeufe": laeufe,
                           "ausgaben_gleich": len(set(ausgaben)) == 1}
            f.write(json.dumps(eintrag, ensure_ascii=False) + "\n")
            if nr % 10 == 0 and eintrag["laeufe"]:
                ms = statistics.median(l["gesamt_ms"] for l in eintrag["laeufe"])
                print(f"{nr}/{len(diktate)}  zuletzt {ms:.0f} ms", flush=True)
    print(f"fertig: {ziel}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
