#!/usr/bin/env python3
"""Doc-consistency tests (audit A3, A7).

Guards two contradictions found in Phase 0:
  A3 — orchestrator.md must NOT say it never tests; it owns all exploitation
       and validation (AGENTS.md §9 / ORCHESTRATION.md).
  A7 — hunt.md Step 0 must be CONDITIONAL on login.md, not a hard block.
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

ORCHESTRATOR = ROOT / "runtime" / "opencode" / "agents" / "orchestrator.md"
HUNT = ROOT / ".opencode" / "commands" / "hunt.md"

# Phrases that would re-introduce the contradiction with AGENTS.md §9.
BANNED_IN_ORCHESTRATOR = (
    "never performs testing itself",
    "assign work to recon/hunter",
    "exploit-phase work only after recon",
)


class TestOrchestratorContract(unittest.TestCase):
    def test_no_banned_phrases(self):
        text = ORCHESTRATOR.read_text(encoding="utf-8").lower()
        for phrase in BANNED_IN_ORCHESTRATOR:
            self.assertNotIn(
                phrase, text,
                f"orchestrator.md contradicts AGENTS.md §9: contains '{phrase}'",
            )

    def test_declares_exploitation_ownership(self):
        text = ORCHESTRATOR.read_text(encoding="utf-8").lower()
        self.assertIn("all exploitation", text)
        self.assertIn("validation", text)


class TestHuntStep0Conditional(unittest.TestCase):
    def test_not_a_hard_block(self):
        text = HUNT.read_text(encoding="utf-8")
        self.assertNotIn("MANDATORY BEFORE EVERYTHING", text)
        self.assertNotIn(
            "Do NOT start any recon, scope lock, fuzzing, or testing before the mail inbox is logged in",
            text,
        )

    def test_has_unconfigured_path(self):
        text = HUNT.read_text(encoding="utf-8")
        self.assertIn("UNCONFIGURED", text)
        self.assertIn("login.md.example", text)


if __name__ == "__main__":
    unittest.main()
