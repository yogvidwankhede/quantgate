"""Compare candidate runs with the reference run and give PASS, WARN or BLOCK.

The rules are fixed in docs/protocol.md, written before the benchmark was run.
"""
import json
import math

from . import stats

MARGIN, FLIP_PASS, FLIP_BLOCK = 0.03, 0.05, 0.15
SLICE_BLOCK = 0.10
ALPHA = 0.05
ORDER = ["PASS", "WARN", "BLOCK"]


def choice_scores(row, rule="sum"):
    """Per-choice scores: summed log-likelihood, or its mean per token."""
    if rule == "sum":
        return row["logprob"]
    return [s / t for s, t in zip(row["logprob"], row["tokens"])]


def softmax(scores):
    peak = max(scores)
    weights = [math.exp(s - peak) for s in scores]
    total = sum(weights)
    return [w / total for w in weights]


def predict(row, rule="sum"):
    scores = choice_scores(row, rule)
    return max(range(len(scores)), key=scores.__getitem__)


def load(path):
    with open(path) as f:
        return [json.loads(line) for line in f]


def pair(reference, candidate):
    """Rows of both runs in the same item order; refuses runs that do not match."""
    ref = {x["id"]: x for x in reference}
    cand = {x["id"]: x for x in candidate}
    if not ref or ref.keys() != cand.keys() or len(ref) != len(reference) or len(cand) != len(candidate):
        raise ValueError("reference and candidate must cover the same non-empty set of unique items")
    ids = sorted(ref)
    for i in ids:
        if ref[i]["answer"] != cand[i]["answer"] or len(ref[i]["logprob"]) != len(cand[i]["logprob"]):
            raise ValueError(f"item {i} differs between the two runs")
    return [ref[i] for i in ids], [cand[i] for i in ids]


def discordance(ref, cand, rule="sum"):
    lost = gained = flips = 0
    for a, b in zip(ref, cand):
        pa, pb = predict(a, rule), predict(b, rule)
        flips += pa != pb
        lost += pa == a["answer"] and pb != b["answer"]
        gained += pa != a["answer"] and pb == b["answer"]
    return lost, gained, flips


def _confidence(rows, rule):
    probs = [softmax(choice_scores(x, rule)) for x in rows]
    top = [max(p) for p in probs]
    hit = [predict(x, rule) == x["answer"] for x in rows]
    brier = sum(sum((q - (i == x["answer"])) ** 2 for i, q in enumerate(p)) for p, x in zip(probs, rows))
    return probs, top, stats.expected_calibration_error(top, hit), brier / len(rows)


def measure(reference, candidate, alpha=ALPHA, rule="sum"):
    """All metrics for one candidate. alpha is this candidate's share of the family-wise level."""
    ref, cand = pair(reference, candidate)
    n = len(ref)
    lost, gained, flips = discordance(ref, cand, rule)
    ref_probs, ref_top, ref_ece, ref_brier = _confidence(ref, rule)
    probs, top, ece, brier = _confidence(cand, rule)

    # Flip rate within thirds of the reference's confidence, least confident first.
    by_conf = sorted(range(n), key=ref_top.__getitem__)
    thirds = [by_conf[n * k // 3:n * (k + 1) // 3] for k in range(3)]
    flip_by_conf = [sum(predict(ref[i], rule) != predict(cand[i], rule) for i in t) / max(len(t), 1)
                    for t in thirds]

    slices = {}
    for name in sorted({x["category"] for x in ref}):
        idx = [i for i in range(n) if ref[i]["category"] == name]
        l, g, f = discordance([ref[i] for i in idx], [cand[i] for i in idx], rule)
        slices[name] = {
            "n": len(idx), "lost": l, "gained": g, "flip_rate": f / len(idx),
            "reference_accuracy": sum(predict(ref[i], rule) == ref[i]["answer"] for i in idx) / len(idx),
            "drop": (l - g) / len(idx), "p": stats.mcnemar_exact(l, g),
        }

    return {
        "n": n,
        "accuracy": sum(predict(x, rule) == x["answer"] for x in cand) / n,
        "reference_accuracy": sum(predict(x, rule) == x["answer"] for x in ref) / n,
        "drop": (lost - gained) / n,
        "drop_ci": stats.bootstrap_diff_ci(lost, gained, n, alpha),
        "flips": flips,
        "flip_rate": flips / n,
        "flip_ci": stats.clopper_pearson(flips, n, alpha),
        "lost": lost,
        "gained": gained,
        "mcnemar_p": stats.mcnemar_exact(lost, gained),
        "tvd": sum(sum(abs(a - b) for a, b in zip(p, q)) / 2 for p, q in zip(ref_probs, probs)) / n,
        "confidence_shift": sum(b - a for a, b in zip(ref_top, top)) / n,
        "ece": ece, "reference_ece": ref_ece,
        "brier": brier, "reference_brier": ref_brier,
        "mean_kl": sum(x["kl"] for x in cand) / n,
        "top1_agreement": sum(x["top1_agree"] for x in cand) / n,
        "flip_rate_by_confidence": flip_by_conf,
        "slices": slices,
    }


def verdict(r):
    """Overall rule first, then the category rule can only make the verdict stricter."""
    low, high = r["drop_ci"]
    flip_low, flip_high = r["flip_ci"]
    if low > MARGIN or flip_low > FLIP_BLOCK:
        out = "BLOCK"
    elif high <= MARGIN and flip_high <= FLIP_PASS:
        out = "PASS"
    else:
        out = "WARN"
    for s in r["slices"].values():
        if s["holm_p"] < ALPHA and s["drop"] > MARGIN:
            out = max(out, "BLOCK" if s["drop"] > SLICE_BLOCK else "WARN", key=ORDER.index)
    return out


def evaluate(reference, candidates, rule="sum"):
    """Gate a family of candidates: {name: rows}. Corrects for the number of candidates."""
    if not candidates:
        raise ValueError("no candidates")
    share = ALPHA / len(candidates)
    results = {name: measure(reference, rows, share, rule) for name, rows in candidates.items()}
    overall = stats.holm([r["mcnemar_p"] for r in results.values()])
    cells = [s for r in results.values() for s in r["slices"].values()]
    for s, p in zip(cells, stats.holm([s["p"] for s in cells])):
        s["holm_p"] = p
    for r, p in zip(results.values(), overall):
        r["holm_p"] = p
        r["verdict"] = verdict(r)
    return results


def _p(value):
    return "<0.001" if value < 0.001 else f"{value:.3f}"


def markdown(results):
    """The report committed under results/."""
    first = next(iter(results.values()))
    level = 100 * (1 - ALPHA / len(results))
    out = [f"{first['n']} items. Reference accuracy {first['reference_accuracy']:.3f}. "
           f"Intervals are {level:.2f}% so that all {len(results)} hold together at 95%.\n",
           "## Gate\n",
           "| Candidate | Accuracy | Drop (CI) | Flip rate (CI) | Lost / gained | Holm p | Verdict |",
           "|---|---|---|---|---|---|---|"]
    for name, r in results.items():
        out.append(f"| {name} | {r['accuracy']:.3f} | {r['drop']:+.3f} ({r['drop_ci'][0]:+.3f}, {r['drop_ci'][1]:+.3f}) "
                   f"| {r['flip_rate']:.3f} ({r['flip_ci'][0]:.3f}, {r['flip_ci'][1]:.3f}) "
                   f"| {r['lost']} / {r['gained']} | {_p(r['holm_p'])} | {r['verdict']} |")
    out += ["\n## Distribution and confidence\n",
            "| Candidate | TVD | Confidence shift | ECE (ref) | Brier (ref) | Next-token KL | Top-1 | "
            "Flips by reference confidence, low / mid / high |",
            "|---|---|---|---|---|---|---|---|"]
    for name, r in results.items():
        out.append(f"| {name} | {r['tvd']:.4f} | {r['confidence_shift']:+.4f} "
                   f"| {r['ece']:.3f} ({r['reference_ece']:.3f}) | {r['brier']:.3f} ({r['reference_brier']:.3f}) "
                   f"| {r['mean_kl']:.4f} | {r['top1_agreement']:.3f} "
                   f"| {' / '.join(f'{v:.3f}' for v in r['flip_rate_by_confidence'])} |")
    names = list(results)
    out += ["\n## By category: accuracy drop / flip rate (* = Holm p < 0.05 across every cell)\n",
            "| Category | Ref. accuracy | " + " | ".join(names) + " |",
            "|---|---|" + "---|" * len(names)]
    for cat, s in first["slices"].items():
        cells = [f"{results[n]['slices'][cat]['drop']:+.3f}{'*' if results[n]['slices'][cat]['holm_p'] < ALPHA else ''}"
                 f" / {results[n]['slices'][cat]['flip_rate']:.3f}" for n in names]
        out.append(f"| {cat} | {s['reference_accuracy']:.3f} | " + " | ".join(cells) + " |")
    return "\n".join(out) + "\n"
