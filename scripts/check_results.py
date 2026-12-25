"""Fail if a committed report does not follow from its committed rows."""
import contextlib
import io
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from quantgate import power  # noqa: E402
import summarize  # noqa: E402
from quantgate.__main__ import main  # noqa: E402

REPORTS = {"report.md": "sum", "report_mean_scoring.md": "mean"}


def check():
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        for report in sorted(ROOT.glob("results/*/report*.md")):
            if report.parent.name == "v1-pilot":
                continue
            fresh = Path(tmp, report.name)
            with contextlib.redirect_stdout(io.StringIO()):
                main(["gate", str(report.parent), "--scoring", REPORTS[report.name], "--out", str(fresh)])
            if fresh.read_text() != report.read_text():
                bad.append(str(report.relative_to(ROOT)))
    saved = ROOT / "results" / "power.md"
    if saved.exists() and power.report() != saved.read_text():
        bad.append("results/power.md")
    for name, text in summarize.outputs().items():
        path = ROOT / name
        if not path.exists() or path.read_text() != text:
            bad.append(name)
    return bad


if __name__ == "__main__":
    stale = check()
    if stale:
        print("stale: " + ", ".join(stale))
        sys.exit(1)
    print("results match")
