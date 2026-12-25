# Design

## Question
Which llama.cpp quantization levels change answers while mean accuracy looks unchanged?

## Parts
- `src/runner.cpp`: C++ on the llama.cpp C API. Scores each item's choices by mean token
  log-likelihood, and compares the next-token distribution with the reference
  (KL divergence, top-1 agreement).
- `quantgate/gate.py`: paired bootstrap interval, exact McNemar test, verdict.
- `quantgate/items.py`: seeded items whose answers are computed.
- `run.sh`: quantize, run, gate. One candidate file on disk at a time.

## Gate rules, fixed before any model was run
Accuracy margin 0.03. A flip is a predicted choice that differs from the reference.
- BLOCK: lower 95% bound of the drop > 0.03, or flip rate > 0.15.
- PASS: upper 95% bound of the drop <= 0.03 and flip rate <= 0.05.
- WARN: everything else.

## Alternatives rejected
- Python over llama-server: only partial log-probabilities.
- llama.cpp's perplexity tool: one aggregate number, hides per-item flips.

## Limits
Narrow generated tasks, not a general benchmark. One small model on Apple Silicon.
The reference is a third-party BF16 conversion (unsloth) of Qwen3.5-2B.
