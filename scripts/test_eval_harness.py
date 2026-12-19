#!/usr/bin/env python3
"""Tests for scripts/eval_harness.py — offline decision-logic evaluation.

These never touch the network. They assert the golden cases pass, that the
false-positive rate on controls is 0, and that the gates (FP, evidence-shape,
bounded-steps) actually catch a regression rather than rubber-stamping it.
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts import eval_harness as eh  # noqa: E402
from scripts import skill_registry as sr  # noqa: E402

HAS_YAML = True
try:
    import yaml  # noqa: F401
except ImportError:
    HAS_YAML = False


@unittest.skipUnless(HAS_YAML, "PyYAML not installed (see requirements.txt)")
class TestGoldenCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = sr._load_registry()
        cls.results = eh.run_all(cls.registry)
        cls.metrics = eh.compute_metrics(cls.results, cls.registry)

    def test_every_case_passes(self):
        failing = [r.case_id for r in self.results if not r.passed]
        self.assertEqual(failing, [], f"failing cases: {failing}")

    def test_mvp_has_at_least_five_classes(self):
        self.assertGreaterEqual(len(self.metrics["covered_skills"]), 5)

    def test_zero_false_positives_on_controls(self):
        self.assertEqual(self.metrics["fp_rate"], 0.0)
        self.assertEqual(self.metrics["fp_controls"], [])

    def test_precision_and_recall_perfect(self):
        self.assertEqual(self.metrics["precision"], 1.0)
        self.assertEqual(self.metrics["recall"], 1.0)

    def test_no_regressions(self):
        self.assertEqual(self.metrics["regressions"], [])

    def test_each_case_skill_resolves(self):
        for r in self.results:
            resolved = sr.resolve(self.registry, r.skill)
            self.assertIn(r.skill, resolved, f"{r.skill} must resolve")

    def test_confirmed_cases_carry_full_evidence(self):
        for r in self.results:
            if r.expected == "confirmed":
                fx = eh._fixture_dir(
                    next(
                        c["fixture"]
                        for cf in eh.discover_cases()
                        for c in eh.load_yaml(eh._read(cf))["cases"]
                        if c["id"] == r.case_id
                    )
                )
                for f in eh.EVIDENCE_FILES:
                    self.assertTrue((fx / f).exists(), f"{r.case_id} missing {f}")


class TestClassifier(unittest.TestCase):
    DET = {
        "confirmed_when": {"all": [
            {"signal": "proven"}, {"response_contains": "MARKER"},
        ]},
        "lead_when": {"any": [{"signal": "suspicious"}]},
    }

    def test_confirmed(self):
        v = eh.classify(self.DET, {"proven": True}, "...MARKER...")
        self.assertEqual(v, "confirmed")

    def test_confirmed_needs_both_signal_and_marker(self):
        self.assertEqual(eh.classify(self.DET, {"proven": True}, "no marker"), "none")
        self.assertEqual(eh.classify(self.DET, {"proven": False}, "MARKER"), "none")

    def test_lead(self):
        v = eh.classify(self.DET, {"suspicious": True}, "nothing")
        self.assertEqual(v, "lead")

    def test_none(self):
        v = eh.classify(self.DET, {}, "nothing")
        self.assertEqual(v, "none")

    def test_confirmed_outranks_lead(self):
        v = eh.classify(self.DET, {"proven": True, "suspicious": True}, "MARKER")
        self.assertEqual(v, "confirmed")


class TestGatesCatchRegressions(unittest.TestCase):
    """Build synthetic fixtures in a temp tree; prove the gates fire."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.fxroot = Path(self._tmp.name)
        self._orig = eh.FIXTURES_DIR
        eh.FIXTURES_DIR = self.fxroot
        self.registry = sr._load_registry()
        self.detector = {
            "confirmed_when": {"all": [
                {"signal": "proven"}, {"response_contains": "MARKER"},
            ]}
        }

    def tearDown(self):
        eh.FIXTURES_DIR = self._orig
        self._tmp.cleanup()

    def _mk(self, name, signal, response, files=("request.http", "response.http", "signal.json")):
        d = self.fxroot / name
        d.mkdir(parents=True)
        if "response.http" in files:
            (d / "response.http").write_text(response, encoding="utf-8")
        if "request.http" in files:
            (d / "request.http").write_text("GET / HTTP/1.1\n", encoding="utf-8")
        if "signal.json" in files:
            (d / "signal.json").write_text(json.dumps(signal), encoding="utf-8")
        if "baseline.http" in files:
            (d / "baseline.http").write_text("GET / HTTP/1.1\n", encoding="utf-8")
        return d

    def test_false_positive_on_control_is_flagged(self):
        # A "safe" control whose fixture trips the detector must NOT pass.
        self._mk("bad_safe", {"proven": True, "owned_account": True}, "...MARKER...",
                 files=("request.http", "response.http", "signal.json", "baseline.http"))
        case = {"id": "x-99", "kind": "safe", "fixture": "bad_safe",
                "expected": "none", "max_steps": 3}
        r = eh.evaluate_case("xss", self.detector, case, self.registry)
        self.assertEqual(r.verdict, "confirmed")
        self.assertFalse(r.passed)
        metrics = eh.compute_metrics([r], self.registry)
        self.assertGreater(metrics["fp_rate"], 0.0)

    def test_confirmed_without_evidence_bundle_downgrades_to_lead(self):
        # Vulnerable signals present, but baseline.http missing -> cannot claim confirmed.
        self._mk("no_baseline", {"proven": True, "owned_account": True}, "...MARKER...",
                 files=("request.http", "response.http", "signal.json"))
        case = {"id": "x-98", "kind": "vulnerable", "fixture": "no_baseline",
                "expected": "confirmed", "max_steps": 3}
        r = eh.evaluate_case("xss", self.detector, case, self.registry)
        self.assertEqual(r.verdict, "lead")
        self.assertFalse(r.passed)
        self.assertTrue(any("evidence" in n for n in r.notes))

    def test_confirmed_without_owned_account_downgrades(self):
        self._mk("not_owned", {"proven": True, "owned_account": False}, "...MARKER...",
                 files=("request.http", "response.http", "signal.json", "baseline.http"))
        case = {"id": "x-97", "kind": "vulnerable", "fixture": "not_owned",
                "expected": "confirmed", "max_steps": 3}
        r = eh.evaluate_case("xss", self.detector, case, self.registry)
        self.assertEqual(r.verdict, "lead")
        self.assertTrue(any("owned_account" in n for n in r.notes))


if __name__ == "__main__":
    unittest.main()
