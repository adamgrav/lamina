"""Run from the checkout with python3 -B -m unittest packages/bench/test_benchmark.py."""
import contextlib
import io
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from benchmark import fixtures, measure, mixed_form, name_probes, samples_for, summarize
from malformed import cases


class BenchmarkTests(unittest.TestCase):
    def test_name_probes_have_equal_counts_and_disjoint_spellings(self):
        probes = {label: re.findall(r"&([a-zA-Z0-9]+);", page) for label, page in name_probes()}
        short, table = probes["names-short"], probes["names-table"]
        self.assertEqual(len(short), 2940)
        self.assertEqual(len(table), len(short))
        self.assertEqual(set(short), {"amp", "lt", "gt", "quot", "apos", "nbsp"})
        self.assertEqual(len(set(table)), 245)
        self.assertTrue(set(short).isdisjoint(table))
        self.assertIn("eacute", table)
        self.assertIn("Alpha", table)

    def test_ratios_use_times_from_the_same_round(self):
        rows = "1000 3000 5000\n4000 9000 14000\n10000 8000 2000\n" * 2
        # The ratios of medians would be 2 and 1.25 for these samples.
        self.assertEqual(summarize(samples_for(rows, 6), 2), (2, 4, 2.5, 2.25, 3.5))

    def test_partial_or_invalid_samples_cannot_produce_a_ratio(self):
        for rows in ("", "1 2", "1 2 3 4", "1 2 0", "1 -2 3", "1 2 3\n4 5 6"):
            with self.subTest(rows=rows), self.assertRaises(RuntimeError):
                samples_for(rows, 1)

    def test_records_preserve_input_size_loop_count_and_round_order(self):
        rows = []
        output = "1000 3000 5000\n900 4000 9900"
        with patch("benchmark.subprocess.run", return_value=subprocess.CompletedProcess([], 0, output)):
            with contextlib.redirect_stdout(io.StringIO()):
                measure("fake", [("tiny", "<p>é</p>")], 2, records=rows)
        self.assertEqual(rows, [("tiny", 9, 1024, 0, 1000, 3000, 5000),
                                ("tiny", 9, 1024, 1, 900, 4000, 9900)])

    def test_export_refuses_zero_rounds_and_existing_files(self):
        script = Path(__file__).resolve().parents[2] / "benchmark.py"
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "run.csv"
            for rounds, error in [("0", "timed rounds"), ("6", "overwrite")]:
                if rounds == "6":
                    path.write_text("keep")
                result = subprocess.run([sys.executable, "-B", script, "fake", "--records", path, "--rounds", rounds],
                                        capture_output=True, text=True, timeout=10)
                self.assertEqual(result.returncode, 2)
                self.assertIn(error, result.stderr)
                self.assertEqual(path.read_text() if path.exists() else "", "keep" if rounds == "6" else "")

    def test_missing_local_binary_is_reported_before_running(self):
        script = Path(__file__).resolve().parents[2] / "benchmark.py"
        with tempfile.TemporaryDirectory() as work:
            result = subprocess.run([sys.executable, "-B", script, "./bench", "--rounds", "0"],
                                    cwd=work, text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 2)
        self.assertIn("No benchmark executable at", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_recovery_report_input_count(self):
        self.assertEqual(len({html for _, html in cases()}), 986)

    def test_mixed_form_stays_out_of_the_scaling_set(self):
        expected = [f"{kind}-{size}"
                    for kind in ("prose", "links", "forms", "ignored")
                    for size in (1, 8, 48, 256, 1500, 11500)]
        self.assertEqual([name for name, _ in fixtures()], expected)
        self.assertLess(abs(len(mixed_form().encode()) - 8192), 512)
