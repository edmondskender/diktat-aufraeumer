#!/usr/bin/env bash
# Baut aus einem trainierten LoRA-Adapter eine fertige Q8_0-GGUF-Datei für llama.cpp.
#
# Aufruf:
#   training/export_gguf.sh <adapter-ordner> <ziel.gguf> [basismodell]
#
# Optionale Umgebungsvariablen:
#   LLAMA_CPP_DIR   Pfad zum llama.cpp-Quellcode (Standard: <repo>/llama.cpp, Tag b13418)
#   LLAMA_QUANTIZE  Pfad zu llama-quantize (falls vorhanden: bf16 -> llama-quantize Q8_0;
#                   sonst direkt convert_hf_to_gguf.py --outtype q8_0)
#   MERGED_DIR      Ordner für das zusammengeführte bf16-Modell (wird dann behalten)
#   GERAET          Gerät für zusammenfuehren.py (Standard: cpu)
set -euo pipefail

if [ "$#" -lt 2 ] || [ "$#" -gt 3 ]; then
  echo "Aufruf: $0 <adapter-ordner> <ziel.gguf> [basismodell]" >&2
  exit 1
fi

ADAPTER_DIR="$(realpath "$1")"
ZIEL_GGUF="$(realpath -m "$2")"
BASISMODELL="${3:-}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LLAMA_CPP_DIR="${LLAMA_CPP_DIR:-$(realpath -m "$SCRIPT_DIR/../llama.cpp")}"
LLAMA_TAG="b13418"
GERAET="${GERAET:-cpu}"

if [ ! -f "$ADAPTER_DIR/adapter_config.json" ]; then
  echo "Fehler: Kein LoRA-Adapter unter $ADAPTER_DIR (adapter_config.json fehlt)." >&2
  exit 1
fi

# llama.cpp-Skripte in passender Fassung (b13418) bereitstellen (nur Quellcode, kein CUDA-Bau)
if [ ! -f "$LLAMA_CPP_DIR/convert_hf_to_gguf.py" ]; then
  echo "Lade llama.cpp ($LLAMA_TAG) nach $LLAMA_CPP_DIR ..."
  git clone --depth 1 --branch "$LLAMA_TAG" https://github.com/ggml-org/llama.cpp.git "$LLAMA_CPP_DIR"
fi

TMP_DIR="$(mktemp -d)"
cleanup() {
  rm -rf "$TMP_DIR"
}
trap cleanup EXIT

if [ -n "${MERGED_DIR:-}" ]; then
  ARBEITS_MERGED="$(realpath -m "$MERGED_DIR")"
else
  ARBEITS_MERGED="$TMP_DIR/merged"
fi

mkdir -p "$(dirname "$ZIEL_GGUF")"

START_S="$(date +%s)"

echo "=== Schritt 1/2: Basismodell (bf16) + Adapter zusammenführen ==="
MERGE_CMD=(
  uv run --project "$SCRIPT_DIR" --no-sync
  python "$SCRIPT_DIR/zusammenfuehren.py"
  --adapter "$ADAPTER_DIR"
  --ausgabe "$ARBEITS_MERGED"
  --geraet "$GERAET"
)
if [ -n "$BASISMODELL" ]; then
  MERGE_CMD+=(--basismodell "$BASISMODELL")
fi
"${MERGE_CMD[@]}"

echo "=== Schritt 2/2: GGUF-Export (Q8_0, llama.cpp $LLAMA_TAG) ==="
QUANTIZE_BIN="${LLAMA_QUANTIZE:-$(command -v llama-quantize || true)}"
export PYTHONPATH="$LLAMA_CPP_DIR/gguf-py:$LLAMA_CPP_DIR${PYTHONPATH:+:$PYTHONPATH}"

if [ -n "$QUANTIZE_BIN" ] && [ -x "$QUANTIZE_BIN" ]; then
  echo "Nutze zweistufigen Export: bf16 -> $QUANTIZE_BIN Q8_0"
  TMP_BF16="$TMP_DIR/merged-bf16.gguf"
  uv run --project "$SCRIPT_DIR" --no-sync \
    python "$LLAMA_CPP_DIR/convert_hf_to_gguf.py" "$ARBEITS_MERGED" \
    --outfile "$TMP_BF16" \
    --outtype bf16
  "$QUANTIZE_BIN" "$TMP_BF16" "$ZIEL_GGUF" Q8_0
else
  echo "llama-quantize nicht vorhanden — nutze direkt convert_hf_to_gguf.py --outtype q8_0"
  uv run --project "$SCRIPT_DIR" --no-sync \
    python "$LLAMA_CPP_DIR/convert_hf_to_gguf.py" "$ARBEITS_MERGED" \
    --outfile "$ZIEL_GGUF" \
    --outtype q8_0
fi

DAUER_S="$(( $(date +%s) - START_S ))"
GROESSE="$(du -h "$ZIEL_GGUF" | cut -f1)"
echo "=== Fertig: $ZIEL_GGUF ($GROESSE) in ${DAUER_S} s ==="
