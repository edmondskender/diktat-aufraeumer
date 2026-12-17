#!/usr/bin/env python3
"""Liest die von Hand korrigierte data/test_korrektur.md und schreibt data/test_referenz.jsonl."""

import json
import re
import sys

from gemeinsam import DATEN, lese_jsonl

KOPF = re.compile(r"^## \d+ · id (\d+)$")


def main() -> int:
    roh = {d["id"]: d["raw_text"] for d in lese_jsonl(DATEN / "test_roh.jsonl")}
    referenz, aktuelle_id = {}, None
    for zeile in (DATEN / "test_korrektur.md").read_text().splitlines():
        if m := KOPF.match(zeile):
            aktuelle_id = int(m.group(1))
        elif zeile.startswith("SAUBER:") and aktuelle_id is not None:
            referenz[aktuelle_id] = zeile[len("SAUBER:"):].strip()
            aktuelle_id = None
    fehlt = [i for i in roh if not referenz.get(i)]
    if fehlt:
        print(f"Keine Lösung für {len(fehlt)} Diktate, z. B. id {fehlt[:5]}")
        return 1
    with (DATEN / "test_referenz.jsonl").open("w") as f:
        for i, text in roh.items():
            f.write(json.dumps({"id": i, "raw_text": text, "referenz": referenz[i]}, ensure_ascii=False) + "\n")
    print(f"{len(roh)} Lösungen nach data/test_referenz.jsonl geschrieben")
    return 0


if __name__ == "__main__":
    sys.exit(main())
