#!/usr/bin/env bash
# Convert a Hugging Face snapshot to a BF16 GGUF with llama.cpp's converter, at the same commit
# the results were made with. Needs torch and transformers in $PYTHON.
# usage: scripts/convert.sh <snapshot-dir> <out.gguf>
set -euo pipefail
cd "$(dirname "$0")/.."
snapshot="${1:?usage: scripts/convert.sh <snapshot-dir> <out.gguf>}"
out="${2:?usage: scripts/convert.sh <snapshot-dir> <out.gguf>}"
commit=b1b770d90d94cad9e9ea5b993bdbc383a522fb28
src=work/llama.cpp-convert

if [ ! -d "$src/gguf-py/gguf" ]; then
    mkdir -p "$src"
    git -C "$src" init -q
    git -C "$src" remote add origin https://github.com/ggml-org/llama.cpp 2>/dev/null || true
    git -C "$src" sparse-checkout set --no-cone /convert_hf_to_gguf.py /conversion/ /gguf-py/gguf/
    git -C "$src" fetch -q --depth 1 --filter=blob:none origin "$commit"
    git -C "$src" checkout -q FETCH_HEAD
fi
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$src/gguf-py" "${PYTHON:-python3}" \
    "$src/convert_hf_to_gguf.py" "$snapshot" --outtype bf16 --outfile "$out"
