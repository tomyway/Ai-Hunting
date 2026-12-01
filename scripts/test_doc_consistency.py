#!/usr/bin/env python3
"""Doc-consistency tests (audit A3, A6, A7).

Guards three contradictions found in Phase 0:
  A3 — orchestrator.md must NOT say it never tests; it owns all exploitation
       and validation (AGENTS.md §9 / ORCHESTRATION.md).
  A6 — prioritization.md must reference only canonical registry skill ids
       (or aliases), never the old conceptual "*-testing" placeholder names.
  A7 — hunt.md Step 0 must be CONDITIONAL on login.md, not a hard block.
"""

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

ORCHESTRATOR = ROOT / "runtime" / "opencode" / "agents" / "orchestrator.md"
HUNT = ROOT / ".opencode" / "commands" / "hunt.md"
PRIORITIZATION = ROOT / "prioritization.md"
REGISTRY = ROOT / "runtime" / "registry.json"

# Conceptual placeholder names that pre-date the canonical registry and do
# NOT resolve to any skill (audit A6). They must never reappear.
BANNED_IN_PRIORITIZATION = (
    "idor-testing", "authz-access-control-tester", "privilege-escalation-testing",
    "api-security-testing", "request-response-analyzer",
    "request-response-manipulation", "xss-client-side-testing", "blind-vuln",
    "parameter-analysis-and-guessing", "js-secret-and-api-review",
    "login-security-testing", "forgot-password-testing",
    "two-factor-bypass-testing", "captcha-bypass-testing", "oauth-oidc-testing",
    "saml-testing", "jwt-testing", "okta-attack", "m365-entra-attack",
    "ssrf-redirect-url-testing", "file-upload-testing", "xxe-testing",
    "cache-poisoning-testing", "http-smuggling-testing", "websocket-testing",
    "race-condition-testing", "business-logic-testing", "business-context-analysis",
    "graphql-testing", "cloud-storage-review", "cloud-iam-deep",
    "llm-ai-security-testing",
)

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


class TestPrioritizationSkillIds(unittest.TestCase):
    """A6: the trigger map must point at real, resolvable skills."""

    @classmethod
    def setUpClass(cls):
        reg = json.loads(REGISTRY.read_text(encoding="utf-8"))
        valid = set(reg["skills"].keys())
        valid |= set(reg.get("aliases", {}).keys())
        cls.valid = valid
        cls.text = PRIORITIZATION.read_text(encoding="utf-8")

    def test_no_conceptual_placeholder_names(self):
        for name in BANNED_IN_PRIORITIZATION:
            self.assertNotIn(
                name, self.text,
                f"prioritization.md references non-resolving placeholder '{name}' (A6)",
            )

    def test_trigger_map_tokens_resolve(self):
        # Isolate the §11 trigger-map block (between its header and §12).
        m = re.search(
            r"Trigger map.*?(?=\n## 12\.)", self.text, re.DOTALL,
        )
        self.assertIsNotNone(m, "trigger-map block not found in prioritization.md")
        tokens = set(re.findall(r"`([a-z0-9][a-z0-9-]+)`", m.group(0)))
        self.assertTrue(tokens, "no backtick skill tokens found in trigger map")
        unresolved = sorted(t for t in tokens if t not in self.valid)
        self.assertEqual(
            unresolved, [],
            f"trigger-map skill tokens do not resolve to the registry: {unresolved}",
        )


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
