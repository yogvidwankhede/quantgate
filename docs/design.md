# Design

## Question
Which llama.cpp quantization levels change answers while mean accuracy looks unchanged, and how
much evidence is needed to say so?

## Parts
| Part | Role |
|---|---|
| `src/runner.cpp` | C++ on the llama.cpp C API. Summed log-likelihood and token count per choice; next-token KL and top-1 against a reference dump. |
| `src/items.hpp`, `src/metrics.hpp` | Parsing, output, log-softmax and KL. No llama.cpp dependency, so CI tests them alone. |
| `quantgate/items.py` | Seeded items whose answers are computed. |
| `quantgate/stats.py` | Exact McNemar and Clopper-Pearson, multinomial bootstrap, Holm, calibration error. |
| `quantgate/gate.py` | Pairs runs by item, computes metrics, applies the rules in [protocol.md](protocol.md). |
| `quantgate/power.py` | Item counts needed for the gate's claims. |
| `quantgate/run.py` | Quantize, score, delete; records hashes, versions and file sizes in `meta.json`. |
| `scripts/summarize.py` | Summary table and figure, generated from the rows. |

The runner writes raw per-choice numbers, not decisions. Every metric and verdict can be
recomputed from the committed rows, and CI does so (`scripts/check_results.py`).

## Choices and why
- **Gate on flips as well as accuracy.** Lost and gained answers cancel in mean accuracy.
- **Intervals, not point estimates, decide.** PASS needs evidence of safety and BLOCK evidence of
  harm; a small sample gives WARN instead of a lucky PASS.
- **Paired tests.** Both models answer the same items, so only disagreements carry information
  about the difference.
- **Bonferroni for intervals, Holm for p-values.** Seven candidates are judged at once. Holm is
  uniformly stronger than Bonferroni but does not come with simple matching intervals.
- **Multinomial bootstrap.** A paired difference takes three values, so resampling items is the same
  as drawing three counts. That makes 100,000 resamples cheap and keeps tail quantiles stable.
- **Prompt state is saved once per item** and restored for multi-token choices; single-token choices
  are read from the prompt's last logits. `--redecode 1` feeds the prompt again each time to check
  that this changes nothing. State restore, unlike removing tokens from the memory, also works for
  hybrid and recurrent architectures.
- **16-bit reference dump.** 3,000 items with a 248k vocabulary would take about 3 GB as 32-bit
  floats. Half precision halves it; the values are renormalised on load.
- **ChatML written out.** llama.cpp's template matcher does not know every Jinja template.

## Alternatives rejected
- Python over llama-server: log-probabilities only for a limited set of top tokens.
- llama.cpp's perplexity tool: one aggregate number, hides per-item flips.
- Normal-approximation intervals: poor near a flip rate of zero, where the PASS rule operates.

## Threats to validity
See the limits section of [report.md](report.md).
