# quantgate

A release gate for quantized GGUF models. Average accuracy can barely move while many
individual answers change; this gate measures both and blocks the model if they do.

- C++ runner on the llama.cpp API: per-choice log-likelihoods, KL divergence and top-1 agreement
  against the full-precision reference.
- Paired bootstrap interval, exact McNemar test, PASS / WARN / BLOCK rules fixed before the first run.

## Results
These are the version 1 numbers ([results/v1-pilot](results/v1-pilot)); the version 2 benchmark under
[docs/protocol.md](docs/protocol.md) has not been run yet.

Qwen3.5-2B, BF16 reference (conversion by unsloth), 400 generated items, Apple M4 Max,
llama.cpp 1.0.0 (build 12359). Reference accuracy 0.647.

| Model | Accuracy | Drop (95% CI) | Flip rate | Lost / gained | McNemar p | Mean KL | Top-1 | Verdict |
|---|---|---|---|---|---|---|---|---|
| Q8_0 | 0.645 | +0.003 (-0.007, +0.013) | 0.013 | 3 / 2 | 1.000 | 0.0015 | 0.993 | PASS |
| Q6_K | 0.650 | -0.003 (-0.015, +0.010) | 0.037 | 3 / 4 | 1.000 | 0.0080 | 0.960 | PASS |
| Q5_K_M | 0.642 | +0.005 (-0.013, +0.022) | 0.055 | 7 / 5 | 0.774 | 0.0883 | 0.938 | WARN |
| Q4_K_M | 0.635 | +0.013 (-0.010, +0.035) | 0.122 | 14 / 9 | 0.405 | 0.2916 | 0.915 | WARN |
| Q4_0 | 0.590 | +0.058 (+0.013, +0.100) | 0.300 | 53 / 30 | 0.015 | 0.8830 | 0.527 | BLOCK |
| Q3_K_M | 0.590 | +0.058 (+0.022, +0.092) | 0.223 | 39 / 16 | 0.003 | 0.5015 | 0.790 | BLOCK |
| Q2_K | 0.245 | +0.403 (+0.340, +0.463) | 0.725 | 188 / 27 | 0.000 | 6.3227 | 0.000 | BLOCK |


**Finding.** Q4_K_M lost 1.3 accuracy points, with a 95% interval that includes zero, yet changed
12% of predicted answers (14 lost, 9 gained). An accuracy-only check would not show this.
Q4_0 and Q3_K_M were blocked, and Q2_K collapsed to 0.245.

## Run
    brew install llama.cpp cmake ninja
    pip install -r requirements.txt
    ./run.sh configs/qwen3.5-2b.json

## Limits
The items are narrow generated tasks, not a general benchmark, and one model on one machine
does not transfer to others. The prompt format is Qwen's ChatML. Design notes: [docs/design.md](docs/design.md).
