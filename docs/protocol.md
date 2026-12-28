# Evaluation protocol

Written and committed before the benchmark in `results/` was run. Changes after that point are
listed at the end.

## Question
For each llama.cpp quantization level of a model: does it lose accuracy, and how often does it
answer differently from the full-precision reference?

## What had been seen
The version 1 run (`results/v1-pilot`, 400 items, one model). Its thresholds are kept unchanged.
The new items were tried on the BF16 reference only, with a different seed (1), to check that
categories are neither all solved nor all at chance. No quantized model has been run on them.
After the first reference-only pilot, three categories that scored at or below chance were made
easier (smaller numbers in `arithmetic_chain`, shorter offsets in `dates`, fewer swaps in
`state_tracking`), and a second reference-only pilot was run. `dates` and `state_tracking` stayed
below chance on the reference in that pilot (0.15 and 0.10 on 20 items each); they were left as
they are. Below chance, accuracy has little room to fall, so for those categories the flip rate is
the informative number. The pilots also confirmed that
restoring saved prompt state gives exactly the same log-likelihoods as decoding the prompt again.

## Items
12 generated categories, 250 items each (3,000), seed 2026, answers computed by the generator
(`quantgate/items.py`). Category count and size come from `python -m quantgate power`
(`results/power.md`). 3,000 items are enough for the overall rules. They are not enough to
detect a small regression inside one category: a true drop of 0.05 in 250 items is flagged about
16% of the time, one of 0.10 about 83%.

## Models
Qwen3.5-2B (BF16 GGUF converted by unsloth), and Qwen3.5-0.8B and Qwen3-0.6B (BF16, converted
locally with `scripts/convert.sh`). Each model is its own gating family.

## Candidates
Q8_0, Q6_K, Q5_K_M, Q4_K_M, Q4_0, Q3_K_M, Q2_K, made with `llama-quantize` defaults (no
importance matrix).

## Scoring
Summed log-likelihood of each choice after the chat prompt; the prediction is the highest.
Sensitivity analysis: mean per token (the version 1 rule). A flip is a prediction that differs
from the reference's.

## Controls (reported, never gated)
Same BF16 file: a second run; CPU only instead of Metal; the same items with a reworded closing
instruction. The first two measure the noise floor, the third gives a yardstick for flip rates.

## Gate
Family: the seven candidates of one model. Intervals are two-sided at 1 - 0.05/7 (Bonferroni):
bootstrap for the paired accuracy drop, Clopper-Pearson for the flip rate.

- BLOCK: drop lower bound > 0.03, or flip-rate lower bound > 0.15.
- PASS: drop upper bound <= 0.03 and flip-rate upper bound <= 0.05.
- WARN: anything else (not enough evidence either way).

Category rule, which can only tighten a verdict: exact McNemar per category and candidate, Holm
adjusted over all 84 cells. A significant cell with a drop above 0.10 is BLOCK, above 0.03 WARN.

Overall McNemar p-values are reported Holm adjusted over the seven candidates.

## Reported, not gated
Total variation distance between choice distributions (softmax of the choice scores), change in
top-choice probability, expected calibration error (10 bins), Brier score, next-token KL and
top-1 agreement, and flip rate by thirds of reference confidence.

## Departures
No rule, threshold, item or model changed after the run. Added to the reporting after seeing the
results: a table of what the accuracy rule alone would block, which rules block each candidate,
the guessing baseline and a summary figure (`scripts/summarize.py`).

## Addition: a fourth model (2026-12-27)
Qwen3-1.7B (BF16 GGUF converted by unsloth, revision d7f544ee) was added after the results for the
other three models had been seen, to test a larger model than the one that scores at chance. This
section was committed before any run on it. Items, candidates, scoring, controls, thresholds and
family size are those above. It was not piloted, and it is reported whatever it shows, including
a reference accuracy at chance.
