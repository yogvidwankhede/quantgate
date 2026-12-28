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
