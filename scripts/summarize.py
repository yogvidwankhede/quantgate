"""Write results/summary.md and docs/figures/flips.svg from the committed rows.

Both are generated, so the headline table and figure cannot drift from the data.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from quantgate import gate  # noqa: E402
from quantgate.__main__ import gate_dir  # noqa: E402

MODELS = [("qwen3.5-2b", "Qwen3.5-2B"), ("qwen3-1.7b", "Qwen3-1.7B"), ("qwen3.5-0.8b", "Qwen3.5-0.8B"), ("qwen3-0.6b", "Qwen3-0.6B")]
FLIP, DROP, LINE, INK = "#4269d0", "#d9622b", "#888888", "#222222"


def load_all():
    """[(directory name, label, summed-score results, mean-score results, controls, meta)]."""
    out = []
    for name, label in MODELS:
        d = ROOT / "results" / name
        if not (d / "meta.json").exists():
            continue
        results, controls = gate_dir(d, "sum")
        mean, _ = gate_dir(d, "mean")
        out.append((name, label, results, mean, controls, json.loads((d / "meta.json").read_text())))
    return out


def reasons(r):
    """Which of the protocol's rules, taken alone, would block this candidate."""
    out = []
    if r["drop_ci"][0] > gate.MARGIN:
        out.append("accuracy")
    if r["flip_ci"][0] > gate.FLIP_BLOCK:
        out.append("flips")
    out += [name for name, s in r["slices"].items()
            if s["holm_p"] < gate.ALPHA and s["drop"] > gate.SLICE_BLOCK]
    return ", ".join(out) or "-"


def chance(name):
    """Accuracy of guessing uniformly among each item's choices."""
    rows = gate.load(ROOT / "results" / name / "reference.jsonl")
    return sum(1 / len(x["logprob"]) for x in rows) / len(rows)


def table(data):
    out = ["Candidates blocked, by the full gate and by its accuracy rule alone:\n",
           "| Model | Full gate | Accuracy rule alone |", "|---|---|---|"]
    for _, label, results, _, _, _ in data:
        full = sum(r["verdict"] == "BLOCK" for r in results.values())
        only = sum(r["drop_ci"][0] > gate.MARGIN for r in results.values())
        out.append(f"| {label} | {full} of {len(results)} | {only} of {len(results)} |")
    out.append("")
    for name, label, results, mean, controls, meta in data:
        ref = next(iter(results.values()))["reference_accuracy"]
        size = meta["file_bytes"]
        out += [f"### {label}",
                f"BF16 reference: accuracy {ref:.3f} (guessing: {chance(name):.3f}), {size['reference'] / 1e9:.2f} GB.\n",
                "| Level | Size (GB) | Accuracy drop (CI) | Flip rate (CI) | Verdict | Rules that block | Verdict, mean scoring |",
                "|---|---|---|---|---|---|---|"]
        for level, r in results.items():
            out.append(f"| {level} | {size[level] / 1e9:.2f} | {r['drop']:+.3f} "
                       f"({r['drop_ci'][0]:+.3f}, {r['drop_ci'][1]:+.3f}) | {r['flip_rate']:.3f} "
                       f"({r['flip_ci'][0]:.3f}, {r['flip_ci'][1]:.3f}) | {r['verdict']} | {reasons(r)} "
                       f"| {mean[level]['verdict']} |")
        if controls:
            out.append("\nControls, same BF16 weights, flip rate: " + "; ".join(
                f"{k} {c['flip_rate']:.3f}" for k, c in controls.items()) + ".")
        out.append("")
    return "\n".join(out)


def figure(data):
    width, panel, left, right, top, plot = 760, 230, 50, 12, 44, 150
    height = top + panel * len(data)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
           f'viewBox="0 0 {width} {height}" font-family="system-ui, sans-serif" font-size="12" fill="{INK}">',
           f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
           f'<rect x="{left}" y="12" width="11" height="11" fill="{FLIP}"/>'
           f'<text x="{left + 16}" y="22">answers changed (flip rate)</text>',
           f'<circle cx="{left + 205}" cy="17" r="5" fill="{DROP}"/>'
           f'<text x="{left + 215}" y="22">accuracy lost (drop)</text>',
           f'<text x="{width - right}" y="22" text-anchor="end">whiskers: simultaneous 95% intervals</text>']
    for row, (_, label, results, _, _, _) in enumerate(data):
        y0 = top + panel * row + 30
        peak = max(max(r["flip_ci"][1], r["drop_ci"][1]) for r in results.values())
        step = 0.05 if peak <= 0.3 else 0.1 if peak <= 0.6 else 0.2
        high = step * (int(peak / step) + 1)
        floor = min(min(r["drop_ci"][0] for r in results.values()), 0)
        below = -int(floor / step - 1) if floor < -0.02 else 0
        low = -step * below if below else min(floor, 0)

        def y(v, y0=y0, low=low, high=high):
            return y0 + plot * (high - v) / (high - low)

        out.append(f'<text x="{left}" y="{y0 - 10}" font-weight="600">{label}</text>')
        for k in range(-below, round(high / step) + 1):
            out.append(f'<path d="M{left} {y(k * step):.1f}H{width - right}" stroke="#e4e4e4"/>'
                       f'<text x="{left - 6}" y="{y(k * step) + 4:.1f}" text-anchor="end">{k * step:.0%}</text>')
        for value, text in ((0.05, "flip PASS 5%"), (0.15, "flip BLOCK 15%")):
            out.append(f'<path d="M{left} {y(value):.1f}H{width - right}" stroke="{LINE}" '
                       f'stroke-dasharray="4 3"/><text x="{width - right}" y="{y(value) - 3:.1f}" '
                       f'text-anchor="end" fill="#666666" font-size="10">{text}</text>')
        slot = (width - left - right - 80) / len(results)
        for i, (level, r) in enumerate(results.items()):
            x = left + slot * i + slot * 0.38
            out.append(f'<rect x="{x - 12:.1f}" y="{y(r["flip_rate"]):.1f}" width="24" '
                       f'height="{y(0) - y(r["flip_rate"]):.1f}" fill="{FLIP}"/>')
            for cx, key in ((x, "flip_ci"), (x + 24, "drop_ci")):
                lo, hi = r[key]
                out.append(f'<path d="M{cx:.1f} {y(lo):.1f}V{y(hi):.1f}M{cx - 4:.1f} {y(hi):.1f}h8'
                           f'M{cx - 4:.1f} {y(lo):.1f}h8" stroke="{INK}" fill="none"/>')
            out.append(f'<circle cx="{x + 24:.1f}" cy="{y(r["drop"]):.1f}" r="5" fill="{DROP}"/>')
            out.append(f'<text x="{x + 10:.1f}" y="{y0 + plot + 16}" text-anchor="middle">{level}</text>')
            out.append(f'<text x="{x + 10:.1f}" y="{y0 + plot + 30}" text-anchor="middle" font-size="10" '
                       f'fill="#666666">{r["verdict"]}</text>')
    return "\n".join(out + ["</svg>"]) + "\n"


def outputs():
    data = load_all()
    if not data:
        return {}
    return {"results/summary.md": table(data), "docs/figures/flips.svg": figure(data)}


if __name__ == "__main__":
    for path, text in outputs().items():
        (ROOT / path).parent.mkdir(parents=True, exist_ok=True)
        (ROOT / path).write_text(text)
        print(path)
