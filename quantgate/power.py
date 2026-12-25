"""How many items the gate needs, from the discordance seen in a pilot run."""
from statistics import NormalDist

import numpy as np

from .gate import ALPHA, FLIP_PASS, MARGIN
from . import stats

Z = NormalDist().inv_cdf


def n_non_inferiority(discordance, true_drop, comparisons, power=0.8, margin=MARGIN):
    """Items needed to show a drop is within the margin (paired, one side of a Bonferroni interval)."""
    z = Z(1 - ALPHA / comparisons / 2) + Z(power)
    return int(np.ceil(z**2 * (discordance - true_drop**2) / (margin - true_drop) ** 2))


def n_flip_pass(true_flip, comparisons, power=0.8, limit=FLIP_PASS):
    """Items needed to show the flip rate is within the PASS limit."""
    z_a, z_b = Z(1 - ALPHA / comparisons / 2), Z(power)
    top = z_a * np.sqrt(limit * (1 - limit)) + z_b * np.sqrt(true_flip * (1 - true_flip))
    return int(np.ceil((top / (limit - true_flip)) ** 2))


def simulate_pass_power(n, lost_rate, gained_rate, comparisons, trials=500, seed=0):
    """Share of simulated runs in which the bootstrap upper bound is within the margin."""
    r = np.random.default_rng(seed)
    draws = r.multinomial(n, [lost_rate, gained_rate, 1 - lost_rate - gained_rate], size=trials)
    hits = sum(stats.bootstrap_diff_ci(int(l), int(g), n, ALPHA / comparisons, n_boot=4000)[1] <= MARGIN
               for l, g, _ in draws)
    return hits / trials


def slice_power(drop, gain_rate=0.02, n=250, cells=84, trials=20_000, seed=0):
    """Chance one category's McNemar test passes the strictest Holm step, ALPHA / cells."""
    r = np.random.default_rng(seed)
    draws = r.multinomial(n, [gain_rate + drop, gain_rate, 1 - drop - 2 * gain_rate], size=trials)
    pairs, counts = np.unique(draws[:, :2], axis=0, return_counts=True)
    hits = sum(c for (l, g), c in zip(pairs, counts)
               if l > g and stats.mcnemar_exact(int(l), int(g)) < ALPHA / cells)
    return float(hits / trials)


def report(comparisons=7):
    out = [f"Power 0.80, family-wise level {ALPHA}, {comparisons} candidates (Bonferroni).\n",
           "## Accuracy non-inferiority (margin 0.03)\n",
           "Discordance is the share of items that are correct in one run and wrong in the other.\n",
           "| Discordance | True drop 0 | True drop 0.01 | True drop 0.015 |", "|---|---|---|---|"]
    for d in (0.03, 0.06, 0.10, 0.20):
        out.append(f"| {d:.2f} | " + " | ".join(str(n_non_inferiority(d, t, comparisons))
                                              for t in (0.0, 0.01, 0.015)) + " |")
    out += ["\n## Flip-rate limit (0.05)\n", "| True flip rate | Items needed |", "|---|---|"]
    out += [f"| {f:.3f} | {n_flip_pass(f, comparisons)} |" for f in (0.01, 0.02, 0.03, 0.035)]
    out += ["\n## Simulation check: bootstrap rule, discordance 0.06, true drop 0\n",
            "| Items | Simulated power |", "|---|---|"]
    out += [f"| {n} | {simulate_pass_power(n, 0.03, 0.03, comparisons):.2f} |" for n in (400, 832, 1500, 3000)]
    out += ["\n## One category of 250 items (strictest Holm step, 0.05 / 84)\n",
            "Gains run at 0.02. A large regression in one category is detectable, a small one is not.\n",
            "| True drop in the category | Simulated power |", "|---|---|"]
    out += [f"| {d:.2f} | {slice_power(d):.2f} |" for d in (0.03, 0.05, 0.10, 0.15)]
    return "\n".join(out) + "\n"
