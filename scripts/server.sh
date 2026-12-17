#!/usr/bin/env bash
# Startet llama-server mit einem Modell auf der Nvidia-GPU (Vulkan), gleiche Einstellungen für alle Varianten.
# Aufruf: scripts/server.sh <modell.gguf> [weitere llama-server-Optionen, z. B. --spec-type ngram-simple]
# CUDA statt Vulkan: LLAMA=~/.local/opt/llama.cpp/b13418-cuda12.8/llama-b13418 GERAET=CUDA0 scripts/server.sh ...
set -euo pipefail
LLAMA="${LLAMA:-$HOME/.local/opt/llama.cpp/b13418/llama-b13418}"
MODELL="$1"; shift
exec "$LLAMA/llama-server" \
  --model "$MODELL" \
  --device "${GERAET:-Vulkan1}" \
  --n-gpu-layers 99 \
  --ctx-size 8192 \
  --flash-attn on \
  --parallel 1 \
  --host 127.0.0.1 --port "${PORT:-8080}" \
  --no-webui \
  "$@"
