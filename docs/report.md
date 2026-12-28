# Technical report: answer flips under llama.cpp quantization

## Summary
Across four small Qwen models, llama.cpp quantization changed many answers at levels where mean
accuracy moved little. Under rules fixed before the run, 5 of 7 levels were blocked for
Qwen3.5-2B, 5 of 7 for Qwen3-1.7B, 5 of 7 for Qwen3.5-0.8B and 4 of 7 for Qwen3-0.6B. The accuracy
rule on its own would have blocked 1, 2, 2 and 0. The result comes with a large caveat: the items are hard for models this
small, and rewording the instruction also changes 11 to 22% of answers.

## Method
- **Items.** 12 generated categories, 250 each, seed 2026. The generator computes each answer.
  Four choices everywhere except `boolean_logic` (two), so guessing scores 0.271.
- **Models.** Qwen3.5-2B and Qwen3-1.7B (BF16 GGUF from unsloth); Qwen3.5-0.8B and Qwen3-0.6B
  (converted to BF16 locally). Qwen3-1.7B was added after the other three results were seen; the
  addition was committed to the protocol before its run. Seven levels each, made with `llama-quantize` defaults.
- **Scoring.** Summed log-likelihood of every choice after the chat prompt, computed by a C++
  program on the llama.cpp API. Prediction is the highest; a flip is a prediction that differs from
  BF16's. Mean per token is the sensitivity analysis.
- **Statistics.** Paired by item. Bootstrap interval for the accuracy drop and Clopper-Pearson
  interval for the flip rate, Bonferroni corrected over the seven levels of a model. Exact McNemar
  per category, Holm adjusted over all 84 category cells of a model.
- **Controls.** BF16 run twice, BF16 on CPU only, BF16 with a reworded closing instruction.

The exact rules are in [protocol.md](protocol.md).

## Results
The headline tables are generated into [results/summary.md](../results/summary.md). Full reports:
[2B](../results/qwen3.5-2b/report.md), [1.7B](../results/qwen3-1.7b/report.md), [0.8B](../results/qwen3.5-0.8b/report.md),
[0.6B](../results/qwen3-0.6b/report.md), and the mean-scoring version of each beside it.

![Flip rate and accuracy drop](figures/flips.svg)

### Flips against accuracy
Lost and gained answers cancel. For Qwen3.5-2B at Q5_K_M, 130 answers went from right to wrong and
141 from wrong to right: net accuracy rose 0.4 points while 13.8% of predictions changed. The flip
count also includes changes from one wrong answer to another, which accuracy cannot see at all.

### Which rule did the blocking
Flips block every level that the full gate blocks except one: Qwen3.5-2B Q5_K_M, whose flip rate
(lower bound 0.121) is under the limit, was blocked by the category rule because `divisibility`
fell 12.4 points. `divisibility` is the category the 2B reference handles best (0.888), so it has
the most to lose. It is blocked from Q5_K_M downward.

### Noise floor and yardstick
| Flip rate against BF16 on Metal | 2B | 1.7B | 0.8B | 0.6B |
|---|---|---|---|---|
| Same file, run again | 0.000 | 0.000 | 0.000 | 0.000 |
| Same file, CPU only | 0.005 | 0.006 | 0.008 | 0.006 |
| Same file, reworded instruction | 0.108 | 0.219 | 0.132 | 0.180 |

Backend differences are far below the PASS limit of 0.05. Rewording is not: for 0.6B and 1.7B it
exceeds the BLOCK limit of 0.15. The thresholds come from the first version of this project and were not
calibrated against any harm measure, so read BLOCK as "answers differ a lot from the original",
not as "the model is unfit".

### Confidence
Flips concentrate where the reference is least sure. For Qwen3.5-2B at Q4_K_M the flip rate is
0.436 in the least confident third of items, 0.313 in the middle and 0.060 in the most confident.
Calibration error stays near the reference (0.122) through Q5_K_M, is 0.211 at Q4_0 and 0.427 at
Q2_K. Next-token KL and top-1 agreement are in the full reports.

### Qwen3-1.7B at Q8_0
Q8_0 changes 9.0% of answers on this model and 2.0 to 4.0% on the other three. Next-token KL from
BF16 is also far larger (0.20 against at most 0.008), while the CPU control is as small as
elsewhere, so the difference comes with the Q8_0 file and not with run-to-run noise. We did not
investigate why, and did not compare the unsloth BF16 file tensor by tensor with Qwen's original
weights.

### Sensitivity to the scoring rule
With mean-per-token scoring one verdict changes: Qwen3.5-0.8B Q8_0 goes from WARN to PASS. Its
upper flip bound is 0.051 with summed scoring and 0.044 with mean scoring.

### Non-monotonic levels
Flip rate does not always fall with file size. On Qwen3-0.6B, Q4_K_M flips more than the smaller
Q4_0 (0.302 against 0.251), and Q3_K_M more than Q2_K (0.544 against 0.512). On Qwen3.5-2B,
Q3_K_M has a smaller accuracy drop than Q4_0.

## Limits
- **Floor effects.** Qwen3-0.6B's reference (0.258) is at guessing level (0.271); its accuracy
  drops, including the 7.4 point "gain" at Q3_K_M, mean nothing. Qwen3.5-0.8B (0.342) and
  Qwen3-1.7B (0.362) are close to the floor. In the 2B run several categories are near 0.3. A drop cannot be measured where there
  is nothing to lose.
- **Power.** The power analysis ([results/power.md](../results/power.md)) assumed that about 6% of
  items would be right in one run and wrong in the other. At Q4_K_M the observed share was 14 to
  20%, so accuracy intervals are wider than planned and often straddle the margin (WARN on the
  accuracy rule alone). Within one category of 250 items, small regressions are not detectable.
- **Item construction.** Generated questions with numeric or short answers, asked without
  reasoning. They say nothing about long-form generation, retrieval, tool use or safety behaviour.
- **One machine and one llama.cpp build.** Other backends will differ by at least the CPU control
  and possibly more.
- **Prompt format.** Qwen ChatML with an empty think block only.
- **No importance matrix** and no other quantization recipes.
- **Prior work.** That quantization can change individual answers while aggregate accuracy holds is
  known in the literature. This project claims no novelty; it is a tool and a measured case study,
  and no systematic literature review was done for it.

## Post-hoc material
The accuracy-rule-only comparison, the guessing baseline, the non-monotonicity note and the summary
figure were added after seeing the results. No rule, threshold or item changed.

## Next
See [research.md](research.md).
