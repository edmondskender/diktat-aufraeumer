#!/usr/bin/env bash
# Nachtraining mit neuen Diktaten (Anleitung: docs/nachtrainieren.md).
#
#   scripts/nachtrainieren.sh <lauf>              alle Schritte nacheinander, mit Rückfragen
#   scripts/nachtrainieren.sh <lauf> <schritt>    nur einen Schritt (daten | kopieren | training | holen | messen)
#   scripts/nachtrainieren.sh umstellen <lauf>    Hex-Dienst auf das Modell <lauf> umstellen
#
# Variante mit dreifachen echten Paaren: TRAIN=train_x3.jsonl davor setzen. Abnahme auf den neuen 50: TEST=2.
# <lauf> z. B. lora16-2027-03. Jeder Schritt kann einzeln wiederholt werden.
# Grundregel: Eingabe ist immer Hex' raw_text, die Lösung kommt neu vom Lehrer (Codex),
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
TRAIN="${TRAIN:-train.jsonl}"   # oder train_x3.jsonl (echte Paare dreifach, Entscheidung 53)
TEST="${TEST:-1}"               # 1 = alte 150 (Auswahl), 2 = neue 50 mit Audio (Abnahme)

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
  # Prompt passend zum Modell: ab dem 24.12.2026 mit Begriffsliste (Entscheidung 49).
  case "$lauf" in lora16-lauf1|qlora-lauf1) python3 hex_prompt.py kurz ;; *) python3 hex_prompt.py begriffe ;; esac
  frage "hex.config.ts nach ~/.config/hex kopieren? (Danach in Hex die Netzwerk-Erlaubnis neu erteilen)"
  cp "$PROJEKT/hex/hex.config.ts" "$HOME/.config/hex/hex.config.ts" && hex commands check
}

if [ "${1:-}" = umstellen ]; then umstellen "${2:?Lauf fehlt}"; exit 0; fi
LAUF="${1:?Aufruf: nachtrainieren.sh <lauf> [schritt]}"
NUR="${2:-alle}"
schritt() { [ "$NUR" = alle ] || [ "$NUR" = "$1" ]; }

if schritt daten; then
  echo "== 1. Daten: Whisper lokal, Labels von Codex (ChatGPT-Abo), dann zusammenstellen"
  frage "Neue Trainingsdiktate (nur Text, ohne Testdiktate) an Codex schicken?"
  "$HOME/.local/venvs/whisper/bin/python" whisper_hoeren.py
  python3 codex_labels.py echt
  python3 codex_labels.py synth
  python3 strittig.py
  frage "Strittige Fälle auf der Prüfseite entschieden (python3 pruefseite.py)?"
  python3 daten_zusammenstellen.py | grep -v '^drin'
fi

if schritt kopieren; then
  echo "== 2. train.jsonl und val.jsonl auf den GPU-Server kopieren (enthält echte Diktate)"
  : "${DIKTAT_SERVER:?DIKTAT_SERVER fehlt (in $KONFIG eintragen)}"
  frage "Daten auf den GPU-Server kopieren?"
  scp -q -o BatchMode=yes "$PROJEKT/data/train.jsonl" "$PROJEKT/data/train_x3.jsonl" "$PROJEKT/data/val.jsonl" "$PROJEKT/training/train_lora.py" "$DIKTAT_SERVER:diktat-aufraeumer/data/"
  server 'mv ~/diktat-aufraeumer/data/train_lora.py ~/diktat-aufraeumer/training/train_lora.py; chmod 600 ~/diktat-aufraeumer/data/*.jsonl'
fi

if schritt training; then
  echo "== 3. Training (LoRA 16 Bit, Einstellungen wie lora16-lauf1) und GGUF-Export auf dem Server"
  server nvidia-smi --query-gpu=index,utilization.gpu,memory.used --format=csv,noheader
  [ -n "$GPU" ] || read -r -p "Welche GPU ist frei? " GPU
  server "cd ~/diktat-aufraeumer/training && CUDA_VISIBLE_DEVICES=$GPU uv run --no-sync python train_lora.py \
      --modus lora16 --daten ../data/$TRAIN --eval-daten ../data/val.jsonl \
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
  echo "== 5. Auf den eingefrorenen Testdiktaten (Test $TEST) messen (CUDA, Hex-Dienst kurz aus)"
  systemctl --user stop llama-server.service
  trap 'systemctl --user start llama-server.service' EXIT
  LLAMA="$CUDA_LLAMA" GERAET=CUDA0 TEST="$TEST" PROMPT="${PROMPT:-begriffe}" ./trainiert_messen.sh "$LAUF"
  python3 auswerten.py --test "$TEST"
  echo
  echo "Besser oder gleich gut? Dann: scripts/nachtrainieren.sh umstellen $LAUF"
fi
