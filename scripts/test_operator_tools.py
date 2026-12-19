#!/usr/bin/env python3
"""Tests for the Phase 5 operator CLIs. Offline: temp files only, no network.

Covers response_diff, fp_hash, evidence_pack, scope_parse, report_render and
the shared operator_lib (parsing, noise normalization, redaction).
"""

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts import evidence_pack, fp_hash, operator_lib, report_render  # noqa: E402
from scripts import response_diff, scope_parse  # noqa: E402

HAS_YAML = True
try:
    import yaml  # noqa: F401
except ImportError:
    HAS_YAML = False


def _run_json(main, argv) -> tuple[int, dict]:
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = main(argv)
    out = buf.getvalue().strip()
    return code, (json.loads(out) if out else {})


def _write(tmp: Path, name: str, text: str) -> str:
    p = tmp / name
    p.write_text(text, encoding="utf-8")
    return str(p)


class _Tmp(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.tmp = Path(self._t.name)

    def tearDown(self):
        self._t.cleanup()


# --- operator_lib -----------------------------------------------------------
class TestOperatorLib(unittest.TestCase):
    def test_parse_http_splits_headers_and_body(self):
        msg = operator_lib.parse_http("HTTP/1.1 200 OK\nContent-Type: text/html\n\n<h1>hi</h1>")
        self.assertEqual(msg.status, 200)
        self.assertEqual(msg.header("content-type"), "text/html")
        self.assertEqual(msg.body, "<h1>hi</h1>")

    def test_parse_bare_body(self):
        msg = operator_lib.parse_http("just a body, no framing")
        self.assertIsNone(msg.status)
        self.assertEqual(msg.body, "just a body, no framing")

    def test_normalize_noise_strips_volatile(self):
        a = operator_lib.normalize_noise('{"ts":"2026-01-01T00:00:00Z","csrf":"abcdef123456"}')
        b = operator_lib.normalize_noise('{"ts":"2025-09-09T12:34:56Z","csrf":"zzzzzz999999"}')
        self.assertEqual(a, b)

    def test_redact_removes_secrets(self):
        raw = ("GET /x?token=supersecretvalue HTTP/1.1\n"
               "Authorization: Bearer eyJhbGciOi.payloadpart.sigpart\n"
               "Cookie: session=abc123\n\nbody deadbeefdeadbeefdeadbeefdeadbeef00")
        red = operator_lib.redact(raw)
        self.assertNotIn("supersecretvalue", red)
        self.assertNotIn("abc123", red)
        self.assertNotIn("eyJhbGciOi.payloadpart.sigpart", red)
        self.assertIn("[REDACTED]", red)


# --- response_diff ----------------------------------------------------------
class TestResponseDiff(_Tmp):
    def test_identical_scores_zero(self):
        body = "HTTP/1.1 200 OK\n\n<h1>same</h1>"
        b = _write(self.tmp, "b", body)
        a = _write(self.tmp, "a", body)
        code, out = _run_json(response_diff.main, [b, a])
        self.assertEqual(code, 0)
        self.assertEqual(out["score"], 0)

    def test_noise_only_diff_scores_zero(self):
        b = _write(self.tmp, "b", 'HTTP/1.1 200 OK\nDate: Mon, 01 Jan 2026 00:00:00 GMT\n\n{"csrf":"aaaa1111bbbb"}')
        a = _write(self.tmp, "a", 'HTTP/1.1 200 OK\nDate: Tue, 02 Feb 2027 11:22:33 GMT\n\n{"csrf":"zzzz9999yyyy"}')
        code, out = _run_json(response_diff.main, [b, a])
        self.assertEqual(out["score"], 0, out)

    def test_auth_escalation_shape_scores_four(self):
        b = _write(self.tmp, "b", "HTTP/1.1 403 Forbidden\n\naccess denied")
        a = _write(self.tmp, "a", "HTTP/1.1 200 OK\n\nsecret account data for owned-b")
        code, out = _run_json(response_diff.main, [b, a])
        self.assertEqual(out["score"], 4)
        self.assertTrue(out["auth_escalation_shape"])

    def test_status_change_scores_at_least_two(self):
        b = _write(self.tmp, "b", "HTTP/1.1 200 OK\n\nhello")
        a = _write(self.tmp, "a", "HTTP/1.1 500 Error\n\nhello")
        code, out = _run_json(response_diff.main, [b, a])
        self.assertGreaterEqual(out["score"], 2)
        self.assertTrue(out["status_changed"])

    def test_minor_body_change_scores_one(self):
        b = _write(self.tmp, "b", "HTTP/1.1 200 OK\n\nhello world")
        a = _write(self.tmp, "a", "HTTP/1.1 200 OK\n\nhello worlx")
        code, out = _run_json(response_diff.main, [b, a])
        self.assertEqual(out["score"], 1)

    def test_missing_file_exits_three(self):
        code, _ = _run_json(response_diff.main, ["/nope/a", "/nope/b"])
        self.assertEqual(code, 3)


# --- fp_hash ----------------------------------------------------------------
class TestFpHash(_Tmp):
    RESP = "HTTP/1.1 200 OK\n\n" + ("A" * 200)

    def test_signature_is_deterministic(self):
        s1 = fp_hash.compute_signature(200, "x" * 200)
        s2 = fp_hash.compute_signature(200, "x" * 200)
        self.assertEqual(s1, s2)
        self.assertEqual(len(s1), 8)

    def test_unknown_fp_exits_zero(self):
        resp = _write(self.tmp, "r.http", self.RESP)
        db = _write(self.tmp, "fpdb.md", "# FP DB\n_(none recorded)_\n")
        code, out = _run_json(fp_hash.main, [resp, "--fp-db", db])
        self.assertEqual(code, 0)
        self.assertFalse(out["known_fp"])

    def test_known_fp_exits_nonzero(self):
        resp = _write(self.tmp, "r.http", self.RESP)
        msg = operator_lib.parse_http(self.RESP)
        sig = fp_hash.compute_signature(200, msg.body)
        db = _write(self.tmp, "fpdb.md",
                    f"| pat | idor | benign | confuser | 2026-01-01 | {sig} | 3 |\n")
        code, out = _run_json(fp_hash.main, [resp, "--fp-db", db])
        self.assertEqual(code, 1)
        self.assertTrue(out["known_fp"])
        self.assertEqual(out["signature"], sig)


# --- evidence_pack ----------------------------------------------------------
class TestEvidencePack(_Tmp):
    def test_bundle_written_and_redacted(self):
        base = _write(self.tmp, "base.http",
                      "GET /x HTTP/1.1\nCookie: session=abc123\n\nbaseline")
        atk = _write(self.tmp, "atk.http",
                     "GET /y HTTP/1.1\nAuthorization: Bearer eyJx.yyy.zzz\n\nowned-b data")
        code, out = _run_json(evidence_pack.main, [
            "--root", "example.com", "--sub", "www", "--finding-id", "f-abc123",
            "--baseline", base, "--attack", atk, "--url", "https://example.com/y",
            "--method", "GET", "--impact", "cross-user read",
            "--base-dir", str(self.tmp),
        ])
        self.assertEqual(code, 0)
        bundle = Path(out["bundle"])
        for f in ("baseline.http", "attack.http", "context.md", "impact.md", "fp.md"):
            self.assertTrue((bundle / f).exists(), f)
        self.assertNotIn("abc123", (bundle / "baseline.http").read_text())
        self.assertIn("[REDACTED]", (bundle / "attack.http").read_text())
        self.assertIn("cross-user read", (bundle / "impact.md").read_text())

    def test_missing_input_exits_three(self):
        code = evidence_pack.main([
            "--root", "r", "--sub", "s", "--finding-id", "f-1",
            "--baseline", "/nope", "--attack", "/nope2", "--url", "u",
            "--base-dir", str(self.tmp),
        ])
        self.assertEqual(code, 3)


# --- scope_parse ------------------------------------------------------------
class TestScopeParse(_Tmp):
    POLICY = {
        "program": "Acme",
        "in_scope": ["*.acme.com", {"asset": "api.acme.com", "type": "api"}],
        "out_of_scope": ["blog.acme.com", "*.partner.acme.com"],
    }

    def test_rows_classify_in_and_out(self):
        pol = _write(self.tmp, "p.json", json.dumps(self.POLICY))
        code, out = _run_json(scope_parse.main, [pol])
        self.assertEqual(code, 0)
        scopes = {r["asset"]: r["scope"] for r in out["rows"]}
        self.assertEqual(scopes["*.acme.com"], "in")
        self.assertEqual(scopes["blog.acme.com"], "out")

    def test_decide_wildcard_and_precedence(self):
        pol = _write(self.tmp, "p.json", json.dumps(self.POLICY))
        _, sub = _run_json(scope_parse.main, [pol, "--decide", "shop.acme.com"])
        self.assertEqual(sub["scope"], "in")
        _, blog = _run_json(scope_parse.main, [pol, "--decide", "blog.acme.com"])
        self.assertEqual(blog["scope"], "out")
        _, other = _run_json(scope_parse.main, [pol, "--decide", "evil.example.org"])
        self.assertEqual(other["scope"], "unknown")
        # out-of-scope wildcard beats the in-scope wildcard
        _, partner = _run_json(scope_parse.main, [pol, "--decide", "x.partner.acme.com"])
        self.assertEqual(partner["scope"], "out")

    def test_missing_file_exits_three(self):
        self.assertEqual(scope_parse.main(["/nope.json"]), 3)

    @unittest.skipUnless(HAS_YAML, "PyYAML not installed")
    def test_yaml_policy(self):
        pol = _write(self.tmp, "p.yaml",
                     "program: Acme\nin_scope:\n  - '*.acme.com'\nout_of_scope:\n  - blog.acme.com\n")
        code, out = _run_json(scope_parse.main, [pol])
        self.assertEqual(code, 0)
        self.assertEqual(out["program"], "Acme")


# --- report_render ----------------------------------------------------------
class TestReportRender(_Tmp):
    CONFIRMED = {
        "finding_id": "f-1", "title": "IDOR on orders", "vuln_class": "idor",
        "target": "example.com", "validation_state": "confirmed",
        "severity": "P2 (high)", "severity_justification": "cross-user data read",
        "steps": ["log in as A", "request B's order", "observe B's data"],
        "proof": "GET /api/orders/1002 -> 200 {owner: owned-b}",
        "impact": "As attacker A I read any user's order",
        "remediation": "enforce ownership server-side",
        "references": ["CWE-639"],
    }

    def test_confirmed_finding_renders(self):
        f = _write(self.tmp, "f.json", json.dumps(self.CONFIRMED))
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = report_render.main([f])
        self.assertEqual(code, 0)
        draft = buf.getvalue()
        for section in ("# IDOR on orders", "## Severity", "## Steps to reproduce",
                        "## Proof / evidence", "## Impact", "## Remediation"):
            self.assertIn(section, draft)
        self.assertIn("1. log in as A", draft)

    def test_refuses_non_confirmed(self):
        bad = {**self.CONFIRMED, "validation_state": "lead"}
        f = _write(self.tmp, "bad.json", json.dumps(bad))
        self.assertEqual(report_render.main([f]), 4)

    def test_refuses_missing_proof(self):
        bad = {**self.CONFIRMED}
        bad.pop("proof")
        f = _write(self.tmp, "np.json", json.dumps(bad))
        self.assertEqual(report_render.main([f]), 4)

    def test_refuses_missing_impact(self):
        bad = {**self.CONFIRMED}
        bad.pop("impact")
        f = _write(self.tmp, "ni.json", json.dumps(bad))
        self.assertEqual(report_render.main([f]), 4)

    def test_does_not_invent_missing_fields(self):
        minimal = {k: self.CONFIRMED[k] for k in
                   ("title", "validation_state", "proof", "impact")}
        f = _write(self.tmp, "min.json", json.dumps(minimal))
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = report_render.main([f])
        self.assertEqual(code, 0)
        self.assertIn("_(not provided)_", buf.getvalue())  # placeholder, not fabrication

    def test_evidence_bundle_counts_as_proof(self):
        bundle = self.tmp / "evidence" / "f-1"
        bundle.mkdir(parents=True)
        (bundle / "attack.http").write_text("GET / HTTP/1.1\n", encoding="utf-8")
        f_obj = {k: self.CONFIRMED[k] for k in ("title", "validation_state", "impact")}
        f_obj["evidence_bundle"] = "evidence/f-1"
        f = _write(self.tmp, "eb.json", json.dumps(f_obj))
        code = report_render.main([f, "--base-dir", str(self.tmp), "--out", str(self.tmp / "r.md")])
        self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
