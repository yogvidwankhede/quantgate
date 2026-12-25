Power 0.80, family-wise level 0.05, 7 candidates (Bonferroni).

## Accuracy non-inferiority (margin 0.03)

Discordance is the share of items that are correct in one run and wrong in the other.

| Discordance | True drop 0 | True drop 0.01 | True drop 0.015 |
|---|---|---|---|
| 0.03 | 416 | 933 | 1651 |
| 0.06 | 832 | 1868 | 3314 |
| 0.10 | 1386 | 3116 | 5532 |
| 0.20 | 2772 | 6234 | 11075 |

## Flip-rate limit (0.05)

| True flip rate | Items needed |
|---|---|
| 0.010 | 281 |
| 0.020 | 551 |
| 0.030 | 1332 |
| 0.035 | 2441 |

## Simulation check: bootstrap rule, discordance 0.06, true drop 0

| Items | Simulated power |
|---|---|
| 400 | 0.33 |
| 832 | 0.68 |
| 1500 | 0.98 |
| 3000 | 1.00 |

## One category of 250 items (strictest Holm step, 0.05 / 84)

Gains run at 0.02. A large regression in one category is detectable, a small one is not.

| True drop in the category | Simulated power |
|---|---|
| 0.03 | 0.03 |
| 0.05 | 0.16 |
| 0.10 | 0.83 |
| 0.15 | 0.99 |
