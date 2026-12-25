import unittest

from quantgate import gate, items


def run(correct):
    return [{"id": str(i), "correct": c, "predicted": "a" if c else "b", "kl": 0.0, "top1_agree": True}
            for i, c in enumerate(correct)]


class GateTests(unittest.TestCase):
    def test_identical_runs_pass(self):
        r = gate.compare(run([True] * 90 + [False] * 10), run([True] * 90 + [False] * 10))
        self.assertEqual(("PASS", 0.0, 1.0), (r["verdict"], r["flip_rate"], r["mcnemar_p"]))

    def test_large_drop_blocks(self):
        r = gate.compare(run([True] * 200), run([True] * 160 + [False] * 40))
        self.assertEqual("BLOCK", r["verdict"])
        self.assertLess(r["mcnemar_p"], 0.001)

    def test_silent_flips_block_although_accuracy_is_unchanged(self):
        ref = run([True] * 50 + [False] * 50)
        cand = run([False] * 10 + [True] * 40 + [True] * 10 + [False] * 40)
        r = gate.compare(ref, cand)
        self.assertEqual((0.0, 10, 10, "BLOCK"), (r["drop"], r["lost"], r["gained"], r["verdict"]))

    def test_mismatched_items_are_rejected(self):
        with self.assertRaises(ValueError):
            gate.compare(run([True, True]), run([True]))

    def test_mcnemar_known_value(self):
        self.assertAlmostEqual(0.021484375, gate.mcnemar_exact(9, 1))


class ItemTests(unittest.TestCase):
    def test_items_are_reproducible_and_well_formed(self):
        a = items.generate(per_category=200)
        self.assertEqual(a, items.generate(per_category=200))
        for x in a:
            self.assertEqual(1, x["choices"].count(x["answer"]), x)
            self.assertEqual(len(x["choices"]), len(set(x["choices"])), x)
            if x["category"] == "negation":
                self.assertEqual([x["answer"]], [c for c in x["choices"] if int(c) % 2])


if __name__ == "__main__":
    unittest.main()
