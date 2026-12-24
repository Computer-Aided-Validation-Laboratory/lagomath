"""Run with python -m unittest discover -s benchmarks/eigen."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from analysis import analyse, holm, median_interval, sign_p, signed_rank_p
from benchmark import collect, split_samples


class PairedTests(unittest.TestCase):
    def test_exact_tails(self):
        for test in (sign_p, signed_rank_p):
            self.assertEqual(test([0]*10), 1)
            self.assertEqual(test([-1, 1, -2, 2]), 1)
            self.assertEqual(test([1]*10 + [0]), 2/1024)
        self.assertEqual(sign_p([1, 1, 2, -3]), 10/16)
        self.assertEqual(signed_rank_p([-1, 1, 2, 3]), 6/16)
        self.assertEqual(signed_rank_p([-1, 2, 3, 4]), 4/16)

    def test_holm_monotone_and_bounded(self):
        self.assertEqual(holm([0.8, 0.01, 0.011, 0.9]), [1, 0.04, 0.04, 1])

    def test_median_interval(self):
        self.assertEqual(median_interval(range(5)), (None, None))
        self.assertEqual(median_interval(range(8)), (0, 7))
        self.assertEqual(median_interval(range(24)), (5, 18))

    def test_independent_units_and_stars(self):
        def case(n, samples, ratio):
            return {"rounds": [
                {"lagomath": {"ns": [1]*samples, "stable": True},
                 "eigen": {"ns": [ratio]*samples, "stable": True}}
                for _ in range(n)]}
        rows = [case(4, 500, 2), case(24, 20, 2), case(24, 20, 0.5), case(24, 20, 1)]
        analyse(rows)
        self.assertEqual([r["star"] for r in rows], ["", "*", "*", ""])
        self.assertEqual(rows[0]["sign_p"], 0.125)
        self.assertEqual(rows[1]["sign_holm"], rows[2]["sign_holm"])
        self.assertEqual(rows[1]["eigen_over_zig"], 2)

    def test_star_uses_adjusted_signed_rank_at_one_percent(self):
        def row(ratios):
            return {"rounds": [
                {"lagomath": {"ns": [1, 1], "stable": True},
                 "eigen": {"ns": [r, r], "stable": True}} for r in ratios]}
        # The few negative signs have the smallest absolute log differences.
        rows = [row([0.99]*6 + [2]*18), row([2]*8), row([1]*24)]
        analyse(rows)
        self.assertGreater(rows[0]["sign_holm"], 0.01)
        self.assertEqual(rows[0]["star"], "*")
        self.assertLess(rows[1]["wilcoxon_p"], 0.01)
        self.assertGreater(rows[1]["wilcoxon_holm"], 0.01)
        self.assertEqual(rows[1]["star"], "")

    def test_slow_pilot_does_not_lower_warmup_floor(self):
        args = SimpleNamespace(samples=20, warmup_ms=10, warmup=12)
        plan = dict(calls=64, group=1, estimated_ns=1_000_000)
        with patch("benchmark.timings", side_effect=lambda *args: [200.0]*args[-1]):
            result = collect(None, None, "lagomath", plan, args)
        self.assertEqual(result["retries"], 1)
        self.assertGreaterEqual(result["warmup_ms"], 10)
        self.assertEqual(len(result["ns"]), 20)
        self.assertTrue(result["stable"])

    def test_warmup_floor_and_stability(self):
        self.assertEqual(split_samples([1]*32, 12, 20, 12), (12, True))
        self.assertEqual(split_samples([1]*40, 18, 20, 12), (18, True))
        values = [5]*6 + [1]*12 + [100]*20
        end, stable = split_samples(values, 12, 20, 12)
        self.assertTrue(stable)
        self.assertGreater(end, 12)
        self.assertLessEqual(end, 18)
        self.assertEqual(split_samples([1]*6+[5]*6+[1]*20, 12, 20, 12), (12, False))
