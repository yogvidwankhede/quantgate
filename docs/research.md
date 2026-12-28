# Open questions and next experiments

None of these has been run. Each is a starting point, not a claim that it is unstudied: search
the literature before presenting any result as new.

## 1. Does an importance matrix reduce flips at the same file size?
Make a matrix with `llama-imatrix` from calibration text that does **not** come from
`quantgate/items.py`, then compare two candidates in one config:

    "levels": ["Q4_K_M",
               {"name": "Q4_K_M-imatrix", "type": "Q4_K_M",
                "args": ["--imatrix", "work/calibration.imatrix"]}]

Measure: difference in flip rate, paired over items. Pick the calibration text before looking.

## 2. Which tensors are responsible for the flips?
Keep parts of the model in higher precision and watch the flip rate per byte spent:

    {"name": "Q4_K_M-outF16", "type": "Q4_K_M", "args": ["--output-tensor-type", "f16"]},
    {"name": "Q4_K_M-embF16", "type": "Q4_K_M", "args": ["--token-embedding-type", "f16"]}

`--tensor-type` allows the same per layer.

The first case to explain: Qwen3-1.7B changes 9% of its answers already at Q8_0.

## 3. Can the reference margin predict which items will flip?
No new runs: for each committed row take the gap between the two best reference choices and fit
flip probability against it, per level. Then ask whether a gate that scores only low-margin items
reaches the same verdict with fewer items. Choose the margin cut on one model, test on another.

## 4. Can the gate stop early?
The rules use a fixed item count. A sequential test (for example a confidence sequence for the
flip rate) could stop clear PASS and BLOCK cases early. Replaying committed rows in random order
gives the achieved error rates without new model runs.

## 5. Do multiple-choice flips predict changes in free generation?
Add a generation mode to the runner, produce greedy answers for the same questions without the
options, and compare the flip sets.

## 6. Does the picture hold for reasoning mode, larger models, other backends?
`template: "chatml"` plus generation support for reasoning; larger BF16 files in new configs;
the same configs on CUDA, with `control_cpu` as the noise floor.

## 7. Does it hold on public benchmarks?
The items here are generated. A loader that writes ARC or MMLU questions in the runner's TSV
format (id, category, question, `|`-separated choices, answer) is all that is needed. Check each
dataset's licence, and expect training-set contamination.
