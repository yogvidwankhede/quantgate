#!/usr/bin/env bash
# usage: ./run.sh path/to/model-bf16.gguf
set -euo pipefail
cd "$(dirname "$0")"
ref_model="${1:?usage: ./run.sh model-bf16.gguf}"
levels=(Q8_0 Q6_K Q5_K_M Q4_K_M Q4_0 Q3_K_M Q2_K)

cmake -S . -B build -G Ninja >/dev/null && cmake --build build
mkdir -p work results
python3 -m quantgate.items > work/items.tsv
build/runner --model "$ref_model" --items work/items.tsv --out results/reference.jsonl --dump work/ref.bin 2>work/reference.log

candidates=()
for level in "${levels[@]}"; do
    llama-quantize "$ref_model" "work/$level.gguf" "$level" >"work/$level.quantize.log" 2>&1
    build/runner --model "work/$level.gguf" --items work/items.tsv --out "results/$level.jsonl" --ref work/ref.bin 2>"work/$level.log"
    rm "work/$level.gguf"   # keeps disk use to one candidate at a time
    candidates+=("results/$level.jsonl")
done

# Exit code 1 from the gate means at least one level is blocked.
python3 -m quantgate.gate results/reference.jsonl "${candidates[@]}" | tee results/report.md
