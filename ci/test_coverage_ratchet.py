#!/usr/bin/env python3
"""Tests for ci/coverage_ratchet.py.

The ratchet is the gate, so it is tested before the tests run in CI: a ratchet
that silently passes is worse than no gate, and one that fails at its own floor
would keep the repository red forever, which is the thing it replaced.
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest

RATCHET = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "coverage_ratchet.py"
)

MEASURES = ("statements", "branches", "functions", "lines")


def block(pct):
    return {"total": 100, "covered": int(pct), "skipped": 0, "pct": pct}


def report(**figures):
    values = {measure: figures.get(measure, 100.0) for measure in MEASURES}
    document = {"total": {m: block(values[m]) for m in MEASURES}}
    document["web.js"] = {m: block(values[m]) for m in MEASURES}
    return json.dumps(document)


def history(*points):
    return json.dumps(
        {
            "started": "2026-12-26",
            "points": [
                {"run_id": str(1000 + i), "run_at": "2026-12-31T00:00:00Z", **point}
                for i, point in enumerate(points)
            ],
        }
    )


def run(tmp, report_text, history_text):
    report_path = os.path.join(tmp, "coverage-summary.json")
    history_path = os.path.join(tmp, "coverage-history.json")
    if report_text is not None:
        open(report_path, "w", encoding="utf-8").write(report_text)
    if history_text is not None:
        open(history_path, "w", encoding="utf-8").write(history_text)
    done = subprocess.run(
        [sys.executable, RATCHET, "--report", report_path, "--history", history_path],
        capture_output=True,
        text=True,
    )
    return done.returncode, done.stdout + done.stderr


class RatchetTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = self._tmp.name

    def tearDown(self):
        self._tmp.cleanup()

    def test_no_history_passes_and_says_it_is_the_first_number(self):
        code, out = run(self.tmp, report(statements=48.09), history())
        self.assertEqual(code, 0, out)
        self.assertIn("first number recorded here", out)

    def test_missing_history_file_passes_the_same_way(self):
        code, out = run(self.tmp, report(statements=48.09), None)
        self.assertEqual(code, 0, out)
        self.assertIn("first number recorded here", out)

    def test_at_the_floor_passes(self):
        code, out = run(
            self.tmp,
            report(statements=48.09, branches=50.0, functions=0.0, lines=48.09),
            history({"statements": 48.09, "branches": 50.0, "functions": 0.0, "lines": 48.09}),
        )
        self.assertEqual(code, 0, out)
        self.assertIn("at or above its floor", out)

    def test_above_the_floor_passes(self):
        code, out = run(
            self.tmp,
            report(statements=60.0, branches=55.0, functions=10.0, lines=60.0),
            history({"statements": 48.09, "branches": 50.0, "functions": 0.0, "lines": 48.09}),
        )
        self.assertEqual(code, 0, out)

    def test_below_the_floor_fails_and_names_the_measure(self):
        code, out = run(
            self.tmp,
            report(statements=47.0, branches=50.0, functions=0.0, lines=48.09),
            history({"statements": 48.09, "branches": 50.0, "functions": 0.0, "lines": 48.09}),
        )
        self.assertEqual(code, 1, out)
        self.assertIn("statements fell to 47.00%, below the 48.09%", out)

    def test_the_floor_is_the_best_point_not_the_last(self):
        code, out = run(
            self.tmp,
            report(statements=55.0),
            history(
                {"statements": 60.0, "branches": 50.0, "functions": 0.0, "lines": 60.0},
                {"statements": 55.0, "branches": 50.0, "functions": 0.0, "lines": 55.0},
            ),
        )
        self.assertEqual(code, 1, out)
        self.assertIn("below the 60.00%", out)

    def test_a_missing_report_fails(self):
        code, out = run(self.tmp, None, history({"statements": 48.09}))
        self.assertEqual(code, 2, out)
        self.assertIn("nothing was measured", out)

    def test_an_unreadable_report_fails(self):
        code, out = run(self.tmp, "{not json", history({"statements": 48.09}))
        self.assertEqual(code, 2, out)
        self.assertIn("not a readable coverage report", out)

    def test_a_report_with_no_figures_fails(self):
        code, out = run(self.tmp, json.dumps({"total": {}}), history({"statements": 48.09}))
        self.assertEqual(code, 1, out)

    def test_a_point_with_a_null_measure_is_ignored(self):
        code, out = run(
            self.tmp,
            report(statements=48.09),
            history({"statements": 48.09, "branches": None, "functions": None, "lines": 48.09}),
        )
        self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()
