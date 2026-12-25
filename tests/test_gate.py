import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from quantgate import gate, items, power, run, stats
from quantgate.__main__ import main


def rows(correct, category="c", answer=0):
    """One two-choice row per flag; a wrong row predicts the other choice."""
    return [{"id": f"{category}-{i}", "category": category, "answer": answer,
             "logprob": [-0.1, -2.0] if ok == (answer == 0) else [-2.0, -0.1],
             "tokens": [1, 1], "kl": 0.0, "top1_agree": True} for i, ok in enumerate(correct)]


class StatsTests(unittest.TestCase):
    def test_mcnemar_known_value(self):
        self.assertAlmostEqual(0.021484375, stats.mcnemar_exact(9, 1))
        self.assertEqual(1.0, stats.mcnemar_exact(0, 0))

    def test_clopper_pearson_known_values(self):
        low, high = stats.clopper_pearson(0, 100)
        self.assertEqual(0.0, low)
        self.assertAlmostEqual(1 - 0.025 ** 0.01, high, places=6)
        low, high = stats.clopper_pearson(5, 10)
        self.assertAlmostEqual(0.187086, low, places=5)
        self.assertAlmostEqual(0.812914, high, places=5)

    def test_holm(self):
        self.assertEqual([0.03, 0.06, 0.06], [round(x, 4) for x in stats.holm([0.01, 0.04, 0.03])])

    def test_bootstrap_interval_contains_the_point_and_widens_with_confidence(self):
        a = stats.bootstrap_diff_ci(20, 5, 500, alpha=0.05)
        b = stats.bootstrap_diff_ci(20, 5, 500, alpha=0.005)
        self.assertTrue(b[0] <= a[0] <= 0.03 <= a[1] <= b[1])

    def test_calibration_error(self):
        self.assertAlmostEqual(0.0, stats.expected_calibration_error([0.75] * 4, [1, 1, 1, 0]))
        self.assertAlmostEqual(0.9, stats.expected_calibration_error([0.9] * 4, [0] * 4))


class GateTests(unittest.TestCase):
    def verdict(self, ref, cand):
        return gate.evaluate(ref, {"x": cand})["x"]

    def test_identical_runs_pass(self):
        base = rows([True] * 900 + [False] * 100)
        r = self.verdict(base, base)
        self.assertEqual(("PASS", 0, 1.0, 0.0), (r["verdict"], r["flips"], r["mcnemar_p"], r["tvd"]))

    def test_too_few_items_cannot_pass(self):
        base = rows([True] * 40)
        self.assertEqual("WARN", self.verdict(base, base)["verdict"])

    def test_large_drop_blocks(self):
        r = self.verdict(rows([True] * 200), rows([True] * 160 + [False] * 40))
        self.assertEqual("BLOCK", r["verdict"])
        self.assertLess(r["holm_p"], 0.001)

    def test_flips_block_although_accuracy_is_unchanged(self):
        ref = rows([True] * 500 + [False] * 500)
        cand = rows([False] * 100 + [True] * 400 + [True] * 100 + [False] * 400)
        r = self.verdict(ref, cand)
        self.assertEqual((0.0, 100, 100, "BLOCK"), (r["drop"], r["lost"], r["gained"], r["verdict"]))

    def test_a_category_regression_blocks_even_when_the_total_looks_fine(self):
        ref = rows([True] * 2000, "big") + rows([True] * 100, "small")
        cand = rows([True] * 2000, "big") + rows([True] * 80 + [False] * 20, "small")
        r = self.verdict(ref, cand)
        self.assertLess(r["drop_ci"][1], gate.MARGIN)
        self.assertEqual("BLOCK", r["verdict"])

    def test_mismatched_and_duplicate_items_are_rejected(self):
        with self.assertRaises(ValueError):
            gate.pair(rows([True, True]), rows([True]))
        with self.assertRaises(ValueError):
            gate.pair(rows([True]) * 2, rows([True]) * 2)
        with self.assertRaises(ValueError):
            gate.pair(rows([True], answer=0), rows([True], answer=1))

    def test_scoring_rules_can_disagree(self):
        row = {"logprob": [-1.0, -1.5], "tokens": [1, 3]}
        self.assertEqual((0, 1), (gate.predict(row, "sum"), gate.predict(row, "mean")))


class ItemTests(unittest.TestCase):
    def test_items_are_reproducible_and_well_formed(self):
        a = items.generate(per_category=300)
        self.assertEqual(a, items.generate(per_category=300))
        self.assertEqual(len(a), len({x["id"] for x in a}))
        for x in a:
            self.assertEqual(1, x["choices"].count(x["answer"]), x)
            self.assertEqual(len(x["choices"]), len(set(x["choices"])), x)
            self.assertNotRegex(x["question"] + "".join(x["choices"]), r"[\t\n|]")

    def test_answers_are_right(self):
        for x in items.generate(per_category=100):
            if x["category"] == "divisibility":
                k = int(x["question"].split("multiple of ")[1].split(".")[0])
                self.assertEqual([x["answer"]], [c for c in x["choices"] if int(c) % k])
            if x["category"] == "code_trace":
                text = x["question"]
                scope = {"x": int(text.split("x starts at ")[1].split(" ")[0])}
                exec(text.split("this runs: ")[1].split(" Afterwards")[0], scope)
                self.assertEqual(x["answer"], str(scope["x"]))

    def test_paraphrase_changes_only_the_instruction(self):
        a, b = items.generate(5), items.generate(5, instruction="paraphrase")
        self.assertEqual([x["choices"] for x in a], [x["choices"] for x in b])
        self.assertNotEqual(a[0]["question"], b[0]["question"])


class PowerTests(unittest.TestCase):
    def test_more_discordance_or_comparisons_need_more_items(self):
        base = power.n_non_inferiority(0.06, 0.0, 7)
        self.assertGreater(power.n_non_inferiority(0.12, 0.0, 7), base)
        self.assertLess(power.n_non_inferiority(0.06, 0.0, 1), base)


class ConfigTests(unittest.TestCase):
    def load(self, data):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d, "c.json")
            path.write_text(json.dumps(data))
            return run.load_config(path)

    def test_defaults_and_quantize_options(self):
        c = self.load({"name": "n", "model": "m.gguf"})
        self.assertEqual((run.LEVELS, 250, 2026), (c["levels"], c["per_category"], c["seed"]))
        self.assertEqual(("x", "Q4_K_M", ["--pure"]),
                         run.candidate({"name": "x", "type": "Q4_K_M", "args": ["--pure"]}))

    def test_bad_configs_are_rejected(self):
        for bad in ({"name": "n"}, {"name": "n", "model": "m", "sead": 1},
                    {"name": "n", "model": "m", "levels": ["Q8_0", "Q8_0"]},
                    {"name": "n", "model": "m", "levels": ["reference"]}):
            with self.assertRaises(ValueError):
                self.load(bad)

    def test_shipped_configs_load(self):
        paths = list(Path(__file__).resolve().parent.parent.glob("configs/*.json"))
        self.assertTrue(paths)
        for path in paths:
            self.assertEqual(path.stem, run.load_config(path)["name"])


class CliTests(unittest.TestCase):
    def run_gate(self, files):
        with tempfile.TemporaryDirectory() as d:
            for name, data in files.items():
                Path(d, f"{name}.jsonl").write_text("".join(json.dumps(x) + "\n" for x in data))
            out = Path(d, "report.md")
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = main(["gate", d, "--out", str(out)])
            return code, out.read_text() if out.exists() else ""

    def test_exit_codes_and_controls(self):
        good, bad = rows([True] * 500), rows([False] * 500)
        code, text = self.run_gate({"reference": good, "Q8_0": good, "control_rerun": good})
        self.assertEqual(0, code)
        self.assertIn("## Controls", text)
        self.assertEqual(1, self.run_gate({"reference": good, "Q2_K": bad})[0])
        self.assertEqual(2, self.run_gate({"reference": good})[0])


if __name__ == "__main__":
    unittest.main()
