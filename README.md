# quantgate

A release gate for quantized GGUF models: it compares each quantized file with its BF16 original,
answer by answer, and returns PASS, WARN or BLOCK.

Average accuracy can stay flat while many individual answers change. On 3,000 generated questions,
Qwen3.5-2B at Q4_K_M scored 1.4 points below BF16 (simultaneous 95% interval -0.7 to +3.5) but
gave a **different answer on 27.0% of items** (24.8 to 29.2%).

![Flip rate and accuracy drop for four models at seven quantization levels](docs/figures/flips.svg)

## Results
Four small Qwen models, seven llama.cpp quantization levels each, thresholds fixed
[before the runs](docs/protocol.md), Apple M4 Max, llama.cpp build b1b770d90. Qwen3-1.7B was added
after the other three had been seen, and registered in the protocol before its run.
"Drop" is accuracy lost against BF16; "flip rate" is the share of items whose answer changed.

Candidates blocked, by the full gate and by its accuracy rule alone:

| Model | Full gate | Accuracy rule alone |
|---|---|---|
| Qwen3.5-2B | 5 of 7 | 1 of 7 |
| Qwen3-1.7B | 5 of 7 | 2 of 7 |
| Qwen3.5-0.8B | 5 of 7 | 2 of 7 |
| Qwen3-0.6B | 4 of 7 | 0 of 7 |

### Qwen3.5-2B
BF16 reference: accuracy 0.440 (guessing: 0.271), 3.78 GB.

| Level | Size (GB) | Accuracy drop (CI) | Flip rate (CI) | Verdict | Rules that block | Verdict, mean scoring |
|---|---|---|---|---|---|---|
| Q8_0 | 2.01 | -0.002 (-0.009, +0.004) | 0.025 (0.018, 0.033) | PASS | - | PASS |
| Q6_K | 1.56 | +0.014 (+0.002, +0.025) | 0.086 (0.073, 0.101) | WARN | - | WARN |
| Q5_K_M | 1.41 | -0.004 (-0.018, +0.011) | 0.138 (0.121, 0.155) | BLOCK | divisibility | BLOCK |
| Q4_K_M | 1.27 | +0.014 (-0.007, +0.035) | 0.270 (0.248, 0.292) | BLOCK | flips, divisibility | BLOCK |
| Q4_0 | 1.20 | +0.053 (+0.029, +0.077) | 0.394 (0.370, 0.418) | BLOCK | flips, divisibility | BLOCK |
| Q3_K_M | 1.10 | +0.034 (+0.009, +0.059) | 0.401 (0.377, 0.425) | BLOCK | flips, divisibility | BLOCK |
| Q2_K | 0.97 | +0.172 (+0.141, +0.203) | 0.681 (0.658, 0.704) | BLOCK | accuracy, flips, arithmetic_chain, boolean_logic, code_trace, divisibility, ordering, table_lookup | BLOCK |

Controls, same BF16 weights, flip rate: cpu 0.005; paraphrase 0.108; rerun 0.000.

### Qwen3-1.7B
BF16 reference: accuracy 0.362 (guessing: 0.271), 3.45 GB.

| Level | Size (GB) | Accuracy drop (CI) | Flip rate (CI) | Verdict | Rules that block | Verdict, mean scoring |
|---|---|---|---|---|---|---|
| Q8_0 | 1.83 | +0.013 (+0.001, +0.025) | 0.090 (0.076, 0.105) | WARN | - | WARN |
| Q6_K | 1.42 | -0.001 (-0.014, +0.012) | 0.123 (0.107, 0.140) | WARN | - | WARN |
| Q5_K_M | 1.26 | +0.020 (+0.003, +0.038) | 0.198 (0.179, 0.219) | BLOCK | flips | BLOCK |
| Q4_K_M | 1.11 | +0.018 (-0.003, +0.040) | 0.318 (0.295, 0.341) | BLOCK | flips, letter_count | BLOCK |
| Q4_0 | 1.05 | -0.002 (-0.024, +0.020) | 0.328 (0.305, 0.352) | BLOCK | flips | BLOCK |
| Q3_K_M | 0.94 | +0.072 (+0.045, +0.099) | 0.509 (0.484, 0.534) | BLOCK | accuracy, flips, alphabetical, letter_count | BLOCK |
| Q2_K | 0.78 | +0.074 (+0.043, +0.105) | 0.650 (0.626, 0.673) | BLOCK | accuracy, flips, letter_count, table_lookup | BLOCK |

Controls, same BF16 weights, flip rate: cpu 0.006; paraphrase 0.219; rerun 0.000.

### Qwen3.5-0.8B
BF16 reference: accuracy 0.342 (guessing: 0.271), 1.56 GB.

| Level | Size (GB) | Accuracy drop (CI) | Flip rate (CI) | Verdict | Rules that block | Verdict, mean scoring |
|---|---|---|---|---|---|---|
| Q8_0 | 0.83 | +0.000 (-0.008, +0.008) | 0.040 (0.031, 0.051) | WARN | - | PASS |
| Q6_K | 0.65 | +0.005 (-0.007, +0.017) | 0.084 (0.071, 0.099) | WARN | - | WARN |
| Q5_K_M | 0.60 | +0.000 (-0.016, +0.017) | 0.189 (0.170, 0.209) | BLOCK | flips | BLOCK |
| Q4_K_M | 0.55 | +0.010 (-0.011, +0.032) | 0.311 (0.288, 0.334) | BLOCK | flips | BLOCK |
| Q4_0 | 0.51 | -0.016 (-0.038, +0.006) | 0.333 (0.310, 0.357) | BLOCK | flips | BLOCK |
| Q3_K_M | 0.48 | +0.058 (+0.032, +0.084) | 0.481 (0.456, 0.505) | BLOCK | accuracy, flips, letter_count | BLOCK |
| Q2_K | 0.44 | +0.098 (+0.068, +0.129) | 0.699 (0.676, 0.722) | BLOCK | accuracy, flips, letter_count, ordering, table_lookup | BLOCK |

Controls, same BF16 weights, flip rate: cpu 0.008; paraphrase 0.132; rerun 0.000.

### Qwen3-0.6B
BF16 reference: accuracy 0.258 (guessing: 0.271), 1.51 GB.

| Level | Size (GB) | Accuracy drop (CI) | Flip rate (CI) | Verdict | Rules that block | Verdict, mean scoring |
|---|---|---|---|---|---|---|
| Q8_0 | 0.80 | -0.001 (-0.006, +0.004) | 0.020 (0.014, 0.028) | PASS | - | PASS |
| Q6_K | 0.62 | -0.008 (-0.017, +0.002) | 0.075 (0.062, 0.088) | WARN | - | WARN |
| Q5_K_M | 0.55 | +0.003 (-0.008, +0.015) | 0.110 (0.095, 0.126) | WARN | - | WARN |
| Q4_K_M | 0.48 | -0.015 (-0.033, +0.004) | 0.302 (0.280, 0.325) | BLOCK | flips | BLOCK |
| Q4_0 | 0.47 | -0.010 (-0.028, +0.008) | 0.251 (0.230, 0.273) | BLOCK | flips | BLOCK |
| Q3_K_M | 0.41 | -0.074 (-0.101, -0.048) | 0.544 (0.519, 0.568) | BLOCK | flips | BLOCK |
| Q2_K | 0.35 | -0.009 (-0.035, +0.016) | 0.512 (0.488, 0.537) | BLOCK | flips | BLOCK |

Controls, same BF16 weights, flip rate: cpu 0.006; paraphrase 0.180; rerun 0.000.

Full tables, with per-category results, calibration and controls, are in `results/<model>/report.md`.

## What the results do and do not show
- **Flips catch what mean accuracy misses.** At Q4_K_M the accuracy rule alone blocks none of the
  four models; the flip rule blocks all four.
- **Rewording one instruction also changes 11 to 22% of answers**, on every model more than Q6_K
  does on that model. A flip is not an error, and these small models are unstable to wording as well
  as to quantization.
- **The items are too hard for the smallest models.** Qwen3-0.6B's BF16 reference scores 0.258
  where guessing scores 0.271, so its accuracy numbers carry no information (Q3_K_M even "gains"
  7.4 points). Its flips show that answers move, not that a model that could do the task got worse.
  Without it, 15 of 21 levels are blocked against 5 by the accuracy rule alone. Qwen3.5-0.8B
  (0.342) and Qwen3-1.7B (0.362) are only modestly above guessing.
- **Size is not a clean variable.** The four models span two Qwen generations and two sources of
  BF16 files, so this is not a size sweep. Q4_K_M flips 27 to 32% on all four.
- **Qwen3-1.7B is unusually sensitive at Q8_0** (9.0% of answers change, against 2.0 to 4.0% for the
  others). The CPU control (0.6%) rules out run-to-run noise. The cause was not investigated.
- **Flip rates depend on the items.** The first version of this project, on 400 easier items,
  measured 12.2% for the 2B model at Q4_K_M ([results/v1-pilot](results/v1-pilot)). Do not carry
  any number here to another task.
- **Some verdicts sit on a threshold.** Qwen3.5-0.8B at Q8_0 is WARN with summed scoring (upper
  flip bound 0.051 against a limit of 0.05) and PASS with mean-per-token scoring.
- **Narrow scope.** Multiple choice only, no free generation, no reasoning mode, one machine,
  default `llama-quantize` settings without an importance matrix.

More in the [technical report](docs/report.md).

## How it works
```mermaid
flowchart LR
  I["items.py<br/>seeded questions,<br/>computed answers"] --> R
  B["BF16 GGUF"] --> R["runner.cpp<br/>llama.cpp C API<br/>score every choice"]
  B --> Q["llama-quantize<br/>one level at a time"] --> R
  R --> J["results/*.jsonl<br/>raw per-choice log-likelihoods"]
  J --> G["gate.py<br/>paired intervals, McNemar,<br/>Holm, calibration"]
  G --> V["PASS / WARN / BLOCK"]
```

A level is blocked if, with simultaneous 95% confidence, accuracy falls by more than 3 points or
more than 15% of answers flip, or if a category drops significantly by more than 10 points. It
passes only if the drop is at most 3 points, at most 5% of answers flip, and no category falls
significantly by more than 3 points.

## Quickstart
Check every committed table and the figure from the raw rows (no model or llama.cpp needed;
Python 3.12, about a minute):

```bash
git clone https://github.com/yogvidwankhede/quantgate && cd quantgate
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/check_results.py
.venv/bin/python -m unittest discover -s tests
```

Run the gate itself on a small sample (48 items, two levels; downloads a 3.8 GB model and needs
about 8 GB of free disk):

```bash
brew install llama.cpp cmake ninja
mkdir -p work && curl -L -o work/Qwen3.5-2B-BF16.gguf https://huggingface.co/unsloth/Qwen3.5-2B-GGUF/resolve/main/Qwen3.5-2B-BF16.gguf
PYTHON=.venv/bin/python ./run.sh configs/smoke.json
```

For a full experiment use `configs/qwen3.5-2b.json`; `configs/qwen3-1.7b.json` also runs on a downloaded file; the
0.8B and 0.6B models need a local conversion. See [reproducing and extending](docs/reproduce.md). `python -m quantgate gate
<results-dir>` exits 1 when a candidate is blocked, so it can gate a CI job.

## Documentation
- [Technical report](docs/report.md): method, results, limits
- [Protocol](docs/protocol.md): the rules written before the run, and departures
- [Design](docs/design.md): choices and rejected alternatives
- [Reproducing and extending](docs/reproduce.md)
- [Open research questions](docs/research.md): next experiments and how to run each

## Licence and third-party terms
The code and the committed results are under [Apache-2.0](LICENSE); to cite the project, see
[CITATION.cff](CITATION.cff).

- **No third-party benchmark data is committed.** Every question is generated by
  [`quantgate/items.py`](quantgate/items.py), and result files hold item ids and scores.
- **Model weights are not included.** The Qwen models used here are published under Apache-2.0 by
  their authors; follow the terms on each model's page.
- **llama.cpp** (MIT) is linked against, not copied into this repository.
