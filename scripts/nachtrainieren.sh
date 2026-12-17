#!/usr/bin/env bash
# Nachtraining mit neuen Diktaten (Anleitung: docs/nachtrainieren.md).
#
#   scripts/nachtrainieren.sh <lauf>              alle Schritte nacheinander, mit Rückfragen
#   scripts/nachtrainieren.sh <lauf> <schritt>    nur einen Schritt (daten | kopieren | training | holen | messen)
#   scripts/nachtrainieren.sh umstellen <lauf>    Hex-Dienst auf das Modell <lauf> umstellen
#
# <lauf> z. B. lora16-2027-03. Jeder Schritt kann einzeln wiederholt werden.
# Grundregel: Eingabe ist immer Hex' raw_text, die Lösung kommt neu vom Lehrermodell,
# nie aus der Ausgabe des eigenen Modells (final_text). Testdiktate nie ins Training.
set -euo pipefail
cd "$(dirname "$0")"
PROJEKT="$(cd .. && pwd)"
MODELLE="$HOME/modelle/diktat"
CUDA_LLAMA="$HOME/.local/opt/llama.cpp/b13418-cuda12.8/llama-b13418"
# Serveradresse (user@host) liegt nur lokal, nicht im Repo:
KONFIG="$HOME/.config/diktat-aufraeumer/server.env"
[ -f "$KONFIG" ] && . "$KONFIG"
GPU="${GPU:-}"

frage() {  # frage "Text" -> bricht ab, wenn nicht j
  read -r -p "$1 [j/N] " a
  [ "$a" = j ] || { echo "Abgebrochen."; exit 1; }
}
server() { : "${DIKTAT_SERVER:?DIKTAT_SERVER fehlt (in $KONFIG eintragen)}"; ssh -o BatchMode=yes "$DIKTAT_SERVER" "$@"; }

umstellen() {
  local lauf="$1" gguf="$MODELLE/$1-q8_0.gguf" dienst="$HOME/.config/systemd/user/llama-server.service"
  [ -f "$gguf" ] || { echo "$gguf fehlt"; exit 1; }
  local alt; alt=$(grep -o '%h/modelle/diktat/[^ ]*\.gguf' "$dienst")
  echo "Bisher: $alt"; echo "Neu:    %h/modelle/diktat/$lauf-q8_0.gguf"
  frage "Hex-Dienst umstellen? (Rückweg: dieselbe Zeile wieder ändern)"
  sed -i "s#$alt#%h/modelle/diktat/$lauf-q8_0.gguf#" "$dienst" "$PROJEKT/hex/llama-server.service"
  systemctl --user daemon-reload && systemctl --user restart llama-server.service
  for _ in $(seq 1 60); do curl -sf http://127.0.0.1:8080/health >/dev/null && break; sleep 1; done
  systemctl --user is-active llama-server.service
}

if [ "${1:-}" = umstellen ]; then umstellen "${2:?Lauf fehlt}"; exit 0; fi
LAUF="${1:?Aufruf: nachtrainieren.sh <lauf> [schritt]}"
NUR="${2:-alle}"
schritt() { [ "$NUR" = alle ] || [ "$NUR" = "$1" ]; }

if schritt daten; then
  echo "== 1. Daten: neue echte Diktate vom Lehrer säubern lassen (nur raw_text, ohne Testdiktate)"
  python3 - <<'PY'
import json
from gemeinsam import DATEN, lese_jsonl
from claude_trainingsdaten import trainingsdiktate, TRAIN_ECHT
fertig = {e["id"] for e in lese_jsonl(TRAIN_ECHT)}
neu = [d for d in trainingsdiktate() if d["id"] not in fertig]
print(f"{len(neu)} neue Trainingsdiktate, {len(fertig)} schon gesäubert.")
print(f"Grobe Kosten (Batch, mit Denken): etwa {len(neu) * 0.004:.2f} $")
PY
  frage "Neue Diktate an die Claude-API schicken?"
  # --anzahl = bisherige Zahl synthetischer Diktate: es werden keine neuen erzeugt.
  python3 claude_trainingsdaten.py batch --anzahl "$(wc -l < "$PROJEKT/data/synth_roh.jsonl")"
  python3 daten_zusammenstellen.py | grep -v '^drin'
fi

if schritt kopieren; then
  echo "== 2. train.jsonl und val.jsonl auf den GPU-Server kopieren (enthält echte Diktate)"
  : "${DIKTAT_SERVER:?DIKTAT_SERVER fehlt (in $KONFIG eintragen)}"
  frage "Daten auf den GPU-Server kopieren?"
  scp -q -o BatchMode=yes "$PROJEKT/data/train.jsonl" "$PROJEKT/data/val.jsonl" "$DIKTAT_SERVER:diktat-aufraeumer/data/"
  server 'chmod 600 ~/diktat-aufraeumer/data/*.jsonl'
fi

if schritt training; then
  echo "== 3. Training (LoRA 16 Bit, Einstellungen wie lora16-lauf1) und GGUF-Export auf dem Server"
  server nvidia-smi --query-gpu=index,utilization.gpu,memory.used --format=csv,noheader
  [ -n "$GPU" ] || read -r -p "Welche GPU ist frei? " GPU
  server "cd ~/diktat-aufraeumer/training && CUDA_VISIBLE_DEVICES=$GPU uv run --no-sync python train_lora.py \
      --modus lora16 --daten ../data/train.jsonl --eval-daten ../data/val.jsonl \
      --epochen 2 --batch-size 8 --grad-accum 2 \
      --ausgabe ausgabe/$LAUF --run-name $LAUF > ausgabe/$LAUF.log 2>&1 && \
    ./export_gguf.sh ausgabe/$LAUF/adapter ausgabe/$LAUF/$LAUF-q8_0.gguf >> ausgabe/$LAUF.log 2>&1; \
    tail -12 ausgabe/$LAUF.log | grep -v Writing"
fi

if schritt holen; then
  echo "== 4. GGUF auf den Laptop holen und Prüfsumme vergleichen"
  : "${DIKTAT_SERVER:?DIKTAT_SERVER fehlt}"
  scp -q -o BatchMode=yes "$DIKTAT_SERVER:diktat-aufraeumer/training/ausgabe/$LAUF/$LAUF-q8_0.gguf" "$MODELLE/$LAUF-q8_0.gguf.teil"
  hier=$(sha256sum "$MODELLE/$LAUF-q8_0.gguf.teil" | cut -c1-64)
  dort=$(server "sha256sum ~/diktat-aufraeumer/training/ausgabe/$LAUF/$LAUF-q8_0.gguf" | cut -c1-64)
  [ "$hier" = "$dort" ] || { echo "Prüfsumme falsch, Datei bleibt .teil"; exit 1; }
  mv "$MODELLE/$LAUF-q8_0.gguf.teil" "$MODELLE/$LAUF-q8_0.gguf"
  echo "ok: $MODELLE/$LAUF-q8_0.gguf"
fi

if schritt messen; then
  echo "== 5. Auf den 150 eingefrorenen Testdiktaten messen (CUDA, Hex-Dienst kurz aus)"
  systemctl --user stop llama-server.service
  trap 'systemctl --user start llama-server.service' EXIT
  LLAMA="$CUDA_LLAMA" GERAET=CUDA0 ./trainiert_messen.sh "$LAUF"
  python3 auswerten.py | cut -d'|' -f2-9 | sed -n "1,2p;/^ roh /p;/lora16-lauf1-cuda-lookup/p;/^ $LAUF/p"
  echo
  echo "Besser oder gleich gut? Dann: scripts/nachtrainieren.sh umstellen $LAUF"
fi
