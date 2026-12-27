"""Run from the checkout with python3 -B -m unittest packages/bench/test_benchmark.py."""
import unittest

from benchmark import fixtures, mixed_form, paired_results


class BenchmarkTests(unittest.TestCase):
    def test_ratios_use_times_from_the_same_round(self):
        rows = "1000 3000 5000\n4000 9000 14000\n10000 8000 2000\n" * 2
        # The ratios of medians would be 2 and 1.25 for these samples.
        self.assertEqual(paired_results(rows, 6, 2), (2, 4, 2.5, 2.25, 3.5))

    def test_partial_or_invalid_samples_cannot_produce_a_ratio(self):
        for rows in ("", "1 2", "1 2 3 4", "1 2 0", "1 -2 3", "1 2 3\n4 5 6"):
            with self.subTest(rows=rows), self.assertRaises(RuntimeError):
                paired_results(rows, 1, 1)

    def test_mixed_form_stays_out_of_the_scaling_set(self):
        expected = [f"{kind}-{size}"
                    for kind in ("prose", "links", "forms", "ignored")
                    for size in (1, 8, 48, 256, 1500, 11500)]
        self.assertEqual([name for name, _ in fixtures()], expected)
        self.assertLess(abs(len(mixed_form().encode()) - 8192), 512)
