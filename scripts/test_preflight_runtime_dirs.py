#!/usr/bin/env python3
"""Regression tests for preflight runtime-dir self-heal (audit A1).

A fresh clone gitignores logs/, so the boot gate must create the runtime log
dirs itself instead of failing. These tests prove ensure_runtime_dirs() creates
the missing dirs, is idempotent, and that every self-healed dir is one the gate
requires.
"""

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts import runtime_preflight as pre  # noqa: E402


class TestRuntimeDirSelfHeal(unittest.TestCase):
    def test_ensure_creates_missing_dirs(self):
        tmp = Path(tempfile.mkdtemp())
        original = pre.ROOT
        try:
            pre.ROOT = tmp
            created = pre.ensure_runtime_dirs()
            self.assertEqual(sorted(created), sorted(pre.RUNTIME_DIRS))
            for rel in pre.RUNTIME_DIRS:
                self.assertTrue((tmp / rel).is_dir(), f"not created: {rel}")
        finally:
            pre.ROOT = original
            shutil.rmtree(tmp, ignore_errors=True)

    def test_idempotent(self):
        tmp = Path(tempfile.mkdtemp())
        original = pre.ROOT
        try:
            pre.ROOT = tmp
            pre.ensure_runtime_dirs()
            self.assertEqual(pre.ensure_runtime_dirs(), [], "second call should create nothing")
        finally:
            pre.ROOT = original
            shutil.rmtree(tmp, ignore_errors=True)

    def test_runtime_dirs_are_required_dirs(self):
        # Self-heal must cover exactly the gitignored dirs the gate requires.
        for rel in pre.RUNTIME_DIRS:
            self.assertIn(rel, pre.REQUIRED_DIRS, f"{rel} self-healed but not gate-required")

    def test_gate_has_no_missing_logs_problem(self):
        # On the real repo the gate self-heals first, so no logs dir is ever missing.
        problems = pre.run_gate(quiet=True)
        logs_missing = [p for p in problems if "missing dir: logs" in p]
        self.assertEqual(logs_missing, [], f"gate reported missing logs dirs: {logs_missing}")


if __name__ == "__main__":
    unittest.main()
