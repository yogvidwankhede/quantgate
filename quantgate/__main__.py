"""Command line: python -m quantgate {run,gate,items,power}."""
import argparse
import json
import sys
from pathlib import Path

from . import gate, items, power, run


def gate_dir(directory, rule="sum"):
    """Gate every quantized level in a results directory and report the controls separately."""
    directory = Path(directory)
    reference = gate.load(directory / "reference.jsonl")
    files = sorted(directory.glob("*.jsonl"))
    candidates = {p.stem: gate.load(p) for p in files
                  if p.stem != "reference" and not p.stem.startswith("control_")}
    order = {name: i for i, name in enumerate(run.LEVELS)}
    candidates = dict(sorted(candidates.items(), key=lambda kv: (order.get(kv[0], len(order)), kv[0])))
    results = gate.evaluate(reference, candidates, rule)
    controls = {p.stem.removeprefix("control_"): gate.measure(reference, gate.load(p), rule=rule)
                for p in files if p.stem.startswith("control_")}
    return results, controls


def controls_markdown(controls):
    out = ["\n## Controls (same BF16 weights; not gated)\n",
           "| Control | Flip rate (95% CI) | Drop | TVD |", "|---|---|---|---|"]
    for name, r in controls.items():
        out.append(f"| {name} | {r['flip_rate']:.3f} ({r['flip_ci'][0]:.3f}, {r['flip_ci'][1]:.3f}) "
                   f"| {r['drop']:+.3f} | {r['tvd']:.4f} |")
    return "\n".join(out) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(prog="quantgate", description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)

    r = sub.add_parser("run", help="run an experiment config, e.g. configs/qwen3.5-2b.json")
    r.add_argument("config")
    r.add_argument("--out", help="result directory (default results/<name>)")
    r.add_argument("--work", default="work", help="directory for temporary files")
    r.add_argument("--runner", default="build/runner")

    g = sub.add_parser("gate", help="gate a results directory; exit code 1 if anything is blocked")
    g.add_argument("directory")
    g.add_argument("--scoring", default="sum", choices=["sum", "mean"])
    g.add_argument("--out", help="also write the report here, plus a .json of every number")

    i = sub.add_parser("items", help="print the generated items as TSV")
    i.add_argument("--per-category", type=int, default=250)
    i.add_argument("--seed", type=int, default=2026)

    w = sub.add_parser("power", help="print the power analysis")
    w.add_argument("--comparisons", type=int, default=len(run.LEVELS))

    a = p.parse_args(argv)
    if a.command == "items":
        sys.stdout.write(items.to_tsv(items.generate(a.per_category, a.seed)))
    elif a.command == "power":
        sys.stdout.write(power.report(a.comparisons))
    elif a.command == "run":
        try:
            config = run.load_config(a.config)
            out = a.out or f"results/{config['name']}"
            run.run(config, out, a.work, a.runner)
        except (OSError, ValueError) as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        print(out)
    else:
        try:
            results, controls = gate_dir(a.directory, a.scoring)
        except (OSError, ValueError, KeyError) as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        text = gate.markdown(results) + (controls_markdown(controls) if controls else "")
        print(text, end="")
        if a.out:
            Path(a.out).write_text(text)
            Path(a.out).with_suffix(".json").write_text(
                json.dumps({"scoring": a.scoring, "candidates": results, "controls": controls}, indent=1) + "\n")
        return 1 if any(x["verdict"] == "BLOCK" for x in results.values()) else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
