# Reproducing and extending

## Requirements
macOS or Linux; CMake, Ninja, a C++17 compiler; llama.cpp installed with `llama-quantize` and
`llama-cli` on the PATH (the results used build b1b770d90); Python 3.12 with `requirements.txt`.
Disk per model: the BF16 file, one quantized file at a time, and a temporary reference dump of
about 1.5 GB.

## Models
Put BF16 GGUF files where the configs expect them.

| Config | How to get the file |
|---|---|
| `configs/qwen3.5-2b.json` | `Qwen3.5-2B-BF16.gguf` from the Hugging Face repo `unsloth/Qwen3.5-2B-GGUF` |
| `configs/qwen3-1.7b.json` | `Qwen3-1.7B-BF16.gguf` from `unsloth/Qwen3-1.7B-GGUF` at revision `d7f544ee` (3.45 GB) |
| `configs/qwen3.5-0.8b.json` | `Qwen/Qwen3.5-0.8B` at revision `2fc06364`, then `scripts/convert.sh` |
| `configs/qwen3-0.6b.json` | `Qwen/Qwen3-0.6B` at revision `c1899de2`, then `scripts/convert.sh` |

`meta.json` in each result directory records the SHA-256 of the file that was used.

## One command per experiment
    ./run.sh configs/qwen3.5-2b.json

This builds the runner, scores the reference, the three controls and every level, and writes
`results/<name>/` (raw rows, `meta.json`, `report.md`, `report.json`, and the mean-scoring
sensitivity report). Items are generated from the seed, so they are identical on every machine.
Log-likelihoods can differ across backends and llama.cpp builds; the `control_cpu` run shows by
how much.

Re-deriving every table from the committed rows needs no model:

    python scripts/check_results.py

The full runs took 35 minutes (0.6B), 43 minutes (0.8B), 82 minutes (1.7B) and 90 minutes (2B) on an Apple M4 Max
that was also running other work. `configs/smoke.json` is a quick end-to-end check, not a result.

Conversion needs `torch` and `transformers` in `$PYTHON`; the script fetches llama.cpp's converter
at the pinned commit into `work/`:

    PYTHON=<python> scripts/convert.sh <hugging-face-snapshot-dir> work/Qwen3-0.6B-BF16.gguf

## Config keys
| Key | Default | Meaning |
|---|---|---|
| `name`, `model` | required | result directory name; BF16 or F16 GGUF path |
| `levels` | the seven in the protocol | quantization types, or `{"name", "type", "args"}` to pass `llama-quantize` options |
| `per_category`, `seed` | 250, 2026 | item generation |
| `template` | `chatml-nothink` | or `chatml` for models without a think block |
| `controls` | `true` | rerun, CPU and paraphrase controls |
| `source` | empty | free text: where the model came from |

## Extension points
- **A new item category:** add a function to `quantgate/items.py` that takes a `random.Random`
  and returns `(question, four or two choices, answer)`, and add it to `KINDS`. Compute the
  answer; do not type it in. Adding a category changes every later item, so use a new result name.
- **A new scoring rule:** `choice_scores` in `quantgate/gate.py`; rows hold summed
  log-likelihoods and token counts.
- **A new metric:** `measure` in `quantgate/gate.py`; it works from the committed rows, so it can
  be applied to old runs without a model.
- **A new quantization recipe:** a `levels` object in a config.
- **A new chat format:** `chat_prompt` in `src/runner.cpp` and the template check beside it.
- **Different gate thresholds:** the constants at the top of `quantgate/gate.py`. State the
  change; the committed verdicts assume the protocol's values.
