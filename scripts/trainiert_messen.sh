#!/usr/bin/env bash
# Misst die feingetunten Modelle (Vergleich 6) auf den 150 Testdiktaten, ohne und mit Lookup-Decoding.
# Gleiche Messbedingungen wie bei den untrainierten Vergleichen (Entscheidung 32), Prompt „kurz“ = Systemprompt aus dem Training.
# Aufruf: scripts/trainiert_messen.sh [lauf ...]   (Standard: qlora-lauf1 lora16-lauf1)
set -euo pipefail
cd "$(dirname "$0")"
M="$HOME/modelle/diktat"
TEST="${TEST:-1}"; PROMPT="${PROMPT:-kurz}"   # neue Modelle: PROMPT=begriffe (Entscheidung 49)
ERG=ergebnisse; [ "$TEST" = 2 ] && ERG=ergebnisse2
LOOKUP=(--spec-type ngram-simple --spec-ngram-simple-size-n 3 --spec-ngram-simple-size-m 16)

[ "$(cat /sys/class/power_supply/AC*/online 2>/dev/null || cat /sys/class/power_supply/ADP*/online)" = 1 ] \
  || { echo "Nicht am Netzteil"; exit 1; }
[ "$(powerprofilesctl get)" = balanced ] || { echo "Profil ist nicht ausgeglichen"; exit 1; }
systemctl --user is-active --quiet hex.service || { echo "Hex läuft nicht"; exit 1; }

messe() {  # messe <variante> <modell> [server-optionen...]
  local name="$1" modell="$2"; shift 2
  [ -f "../data/$ERG/$name.jsonl" ] && { echo "$name schon gemessen"; return; }
  [ -f "$modell" ] || { echo "$modell fehlt, $name übersprungen"; return; }
  ./server.sh "$modell" "$@" > "/tmp/llama-$name.log" 2>&1 &
  local pid=$!
  for _ in $(seq 1 120); do curl -sf http://127.0.0.1:8080/health >/dev/null && break; sleep 1; done
  echo "== $name"
  python3 laufen.py --variante "$name" --prompt "$PROMPT" --test "$TEST" || true
  kill "$pid"; wait "$pid" 2>/dev/null || true
}

for lauf in "${@:-qlora-lauf1 lora16-lauf1}"; do
  for l in $lauf; do
    messe "$l" "$M/$l-q8_0.gguf"
    messe "$l-lookup" "$M/$l-q8_0.gguf" "${LOOKUP[@]}"
  done
done
echo "alle fertig"
