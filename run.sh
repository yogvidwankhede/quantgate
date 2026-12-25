#!/usr/bin/env bash
# One command: build the runner, run an experiment config, write its report.
# usage: ./run.sh configs/qwen3.5-2b.json
set -euo pipefail
cd "$(dirname "$0")"
config="${1:?usage: ./run.sh configs/<name>.json}"
python="${PYTHON:-python3}"

cmake -S . -B build -G Ninja >/dev/null && cmake --build build
out="$("$python" -m quantgate run "$config" | tee /dev/stderr | tail -1)"
# gate exits 1 when a candidate is blocked and 2 on error; only an error stops the script.
"$python" -m quantgate gate "$out" --scoring mean --out "$out/report_mean_scoring.md" >/dev/null || test $? = 1
"$python" -m quantgate gate "$out" --out "$out/report.md" || test $? = 1
