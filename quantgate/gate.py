"""Compare candidate runs with the reference run and give PASS, WARN or BLOCK."""
import argparse
import json
import math
import random
import sys

MARGIN, FLIP_PASS, FLIP_BLOCK = 0.03, 0.05, 0.15  # fixed before any model was run


def bootstrap_ci(diffs, n_boot=10_000, seed=0):
    """95% percentile interval for the mean of paired differences."""
    r = random.Random(seed)
    n = len(diffs)
    means = sorted(sum(r.choices(diffs, k=n)) / n for _ in range(n_boot))
    return means[int(0.025 * n_boot)], means[int(0.975 * n_boot) - 1]


def mcnemar_exact(lost, gained):
    """Two-sided exact p-value on the discordant pairs."""
    n = lost + gained
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, k) for k in range(min(lost, gained) + 1)) / 2**n
    return min(1.0, 2 * tail)


def compare(reference, candidate):
    ref = {x["id"]: x for x in reference}
    cand = {x["id"]: x for x in candidate}
    if not ref or ref.keys() != cand.keys():
        raise ValueError("reference and candidate must cover the same non-empty set of items")
    ids = sorted(ref)
    diffs = [int(ref[i]["correct"]) - int(cand[i]["correct"]) for i in ids]
    lost, gained = diffs.count(1), diffs.count(-1)
    n = len(ids)
    drop = sum(diffs) / n
    low, high = bootstrap_ci(diffs)
    flip_rate = sum(ref[i]["predicted"] != cand[i]["predicted"] for i in ids) / n
    if low > MARGIN or flip_rate > FLIP_BLOCK:
        verdict = "BLOCK"
    elif high <= MARGIN and flip_rate <= FLIP_PASS:
        verdict = "PASS"
    else:
        verdict = "WARN"
    return {
        "n": n,
        "accuracy": sum(cand[i]["correct"] for i in ids) / n,
        "drop": drop,
        "drop_ci": (low, high),
        "flip_rate": flip_rate,
        "lost": lost,
        "gained": gained,
        "mcnemar_p": mcnemar_exact(lost, gained),
        "mean_kl": sum(cand[i]["kl"] for i in ids) / n,
        "top1_agreement": sum(cand[i]["top1_agree"] for i in ids) / n,
        "verdict": verdict,
    }


def report(results):
    head = ("| Model | Accuracy | Drop (95% CI) | Flip rate | Lost / gained | McNemar p | Mean KL | Top-1 | Verdict |\n"
            "|---|---|---|---|---|---|---|---|---|\n")
    rows = "".join(
        f"| {name} | {r['accuracy']:.3f} | {r['drop']:+.3f} ({r['drop_ci'][0]:+.3f}, {r['drop_ci'][1]:+.3f}) "
        f"| {r['flip_rate']:.3f} | {r['lost']} / {r['gained']} | {r['mcnemar_p']:.3f} | {r['mean_kl']:.4f} "
        f"| {r['top1_agreement']:.3f} | {r['verdict']} |\n"
        for name, r in results
    )
    return head + rows


def load(path):
    with open(path) as f:
        return [json.loads(line) for line in f]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference")
    p.add_argument("candidates", nargs="+")
    a = p.parse_args(argv)
    reference = load(a.reference)
    results = [(c.rsplit("/", 1)[-1].removesuffix(".jsonl"), compare(reference, load(c))) for c in a.candidates]
    ref_acc = sum(x["correct"] for x in reference) / len(reference)
    print(f"Reference accuracy: {ref_acc:.3f} on {len(reference)} items\n")
    print(report(results))
    return 1 if any(r["verdict"] == "BLOCK" for _, r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
