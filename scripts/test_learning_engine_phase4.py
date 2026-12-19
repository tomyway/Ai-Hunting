#!/usr/bin/env python3
"""Phase 4 learning-engine hardening tests.

Covers: forward-only schema migrations (temp DB), dedupe by canonical
signature, triage-driven calibration within bounds, JSONL export/import
round-trip, backup-on-mismatch + restore, and the scoring invariants
(score in [0,1], unknown signals ignored, no session-level outcomes in
after_triage). Offline-only: temp SQLite DBs, no network.
"""

import json
import shutil
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from learning_engine import engine as le  # noqa: E402
from learning_engine.core import schema as schema_mod  # noqa: E402
from learning_engine.core.config import (  # noqa: E402
    MAX_SIGNAL_WEIGHT,
    SCHEMA_VERSION,
)
from learning_engine.core.storage import Database  # noqa: E402
from learning_engine.core.validation import canonical_signature, normalize_title  # noqa: E402


class _Tmp(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="le4_"))
        self.eng = le.LearningEngine(root=self.tmp)
        self.eng.init_db()

    def tearDown(self):
        if self.eng.db is not None:
            self.eng.db.close()
            self.eng.db = None
        shutil.rmtree(self.tmp, ignore_errors=True)


# --- 1. Schema migrations ---------------------------------------------------
class TestMigrations(unittest.TestCase):
    def test_fresh_db_reaches_current_version(self):
        tmp = Path(tempfile.mkdtemp(prefix="le4_mig_"))
        try:
            db = Database(tmp / "x.db")
            applied = db.init_schema() or db.migrations_applied
            self.assertEqual(
                db.one("SELECT value FROM meta WHERE key='schema_version'")["value"],
                SCHEMA_VERSION,
            )
            self.assertIn("1.1.0", db.migrations_applied)
            db.close()
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_forward_only_upgrade_from_1_0_0(self):
        # Build a bare v1.0.0 DB by hand, then let the runner upgrade it.
        tmp = Path(tempfile.mkdtemp(prefix="le4_up_"))
        try:
            dbfile = tmp / "old.db"
            conn = sqlite3.connect(str(dbfile))
            for stmt in schema_mod._V1_0_0:
                conn.execute(stmt)
            conn.execute(
                "INSERT OR REPLACE INTO meta (key, value) VALUES ('schema_version','1.0.0')"
            )
            conn.execute(
                """INSERT INTO findings (finding_id,target,vuln_class,title,severity,
                   confidence,evidence,signals,source,created_at)
                   VALUES ('f-old','t','xss','old finding','low',0.3,NULL,'{}',NULL,'2020-01-01T00:00:00Z')"""
            )
            conn.commit()
            conn.close()

            db = Database(dbfile)
            db.init_schema()
            # Old row survived; new column + table exist.
            cols = {r[1] for r in db.execute("PRAGMA table_info(findings)")}
            self.assertIn("signature", cols)
            self.assertIsNotNone(db.one("SELECT 1 AS x FROM findings WHERE finding_id='f-old'"))
            self.assertIsNotNone(
                db.one("SELECT name FROM sqlite_master WHERE type='table' AND name='tuning'")
            )
            self.assertEqual(db.migrations_applied, ["1.1.0"])
            db.close()
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_downgrade_is_refused(self):
        tmp = Path(tempfile.mkdtemp(prefix="le4_dg_"))
        try:
            conn = sqlite3.connect(str(tmp / "future.db"))
            conn.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
            conn.execute("INSERT INTO meta VALUES ('schema_version','9.9.9')")
            conn.commit()
            with self.assertRaises(RuntimeError):
                schema_mod.migrate(conn)
            conn.close()
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_pending_migrations_selection(self):
        self.assertEqual([v for v, _ in schema_mod.pending_migrations(None)],
                         ["1.0.0", "1.1.0"])
        self.assertEqual([v for v, _ in schema_mod.pending_migrations("1.0.0")],
                         ["1.1.0"])
        self.assertEqual(schema_mod.pending_migrations("1.1.0"), [])


# --- 2. Dedupe --------------------------------------------------------------
class TestDedupe(_Tmp):
    def test_normalized_title_drops_ids(self):
        self.assertEqual(normalize_title("IDOR @ /api/orders/1002"),
                         normalize_title("idor @ /api/orders/1003"))

    def test_signature_stable_across_object_ids(self):
        a = canonical_signature("ex.com", "idor", "IDOR @ /api/orders/1002",
                                {"object_reference_guessable": True})
        b = canonical_signature("ex.com", "idor", "IDOR @ /api/orders/1003",
                                {"object_reference_guessable": True})
        self.assertEqual(a, b)

    def test_duplicate_returns_existing_finding(self):
        first = self.eng.record_finding(
            target="ex.com", vuln_class="idor", title="IDOR @ /api/orders/1002",
            signals={"object_reference_guessable": True})
        self.assertEqual(first["status"], "new")
        second = self.eng.record_finding(
            target="ex.com", vuln_class="idor", title="IDOR @ /api/orders/1777",
            signals={"object_reference_guessable": True})
        self.assertEqual(second["status"], "duplicate")
        self.assertEqual(second["finding_id"], first["finding_id"])
        self.assertEqual(self.eng.stats()["findings"], 1)

    def test_distinct_signals_are_not_duplicates(self):
        self.eng.record_finding(target="ex.com", vuln_class="idor",
                                title="IDOR @ /a/1", signals={"a": True})
        self.eng.record_finding(target="ex.com", vuln_class="idor",
                                title="IDOR @ /a/2", signals={"a": True, "b": True})
        self.assertEqual(self.eng.stats()["findings"], 2)


# --- 3. Calibration ---------------------------------------------------------
class TestCalibration(_Tmp):
    def test_get_tuning_weights_in_bounds(self):
        tuning = self.eng.get_tuning()
        for section in ("weights", "calibrated"):
            for w in tuning[section].values():
                self.assertGreaterEqual(w, 0.0)
                self.assertLessEqual(w, 1.0)

    def test_triage_adjusts_signal_weight_within_bounds(self):
        doc = self.eng.after_finding(target="t", endpoint="/e", vulnerability_class="ssrf",
                                     signals={"ssrf_metadata": True},
                                     validation_state="confirmed")
        before = self.eng.get_tuning()["calibrated"]["ssrf_metadata"]
        # A false positive should push the weight down, but never below 0.
        self.eng.after_triage(finding_id=doc["finding_id"], feedback_type="false_positive")
        after = self.eng.get_tuning()["calibrated"]["ssrf_metadata"]
        self.assertLessEqual(after, before)
        self.assertGreaterEqual(after, 0.0)
        self.assertLessEqual(after, MAX_SIGNAL_WEIGHT)

    def test_accepted_triage_raises_relative_to_fp(self):
        d1 = self.eng.after_finding(target="t", endpoint="/e1", vulnerability_class="xss",
                                    signals={"reflection": True}, validation_state="confirmed")
        self.eng.after_triage(finding_id=d1["finding_id"], feedback_type="accepted")
        accepted = self.eng.get_tuning()["calibrated"]["reflection"]
        d2 = self.eng.after_finding(target="t", endpoint="/e2", vulnerability_class="xss",
                                    signals={"reflection": True}, validation_state="confirmed")
        self.eng.after_triage(finding_id=d2["finding_id"], feedback_type="false_positive")
        mixed = self.eng.get_tuning()["calibrated"]["reflection"]
        self.assertLessEqual(mixed, accepted)

    def test_calibrated_weight_never_exceeds_max(self):
        # Hammer with accepted verdicts; weight must stay clamped.
        for _ in range(20):
            d = self.eng.after_finding(target="t", endpoint=f"/e{_}",
                                       vulnerability_class="rce",
                                       signals={"rce": True}, validation_state="confirmed")
            self.eng.after_triage(finding_id=d["finding_id"], feedback_type="accepted")
        self.assertLessEqual(self.eng.get_tuning()["calibrated"]["rce"], MAX_SIGNAL_WEIGHT)


# --- 4. Export / import round-trip ------------------------------------------
class TestRoundTrip(_Tmp):
    def _seed(self):
        d = self.eng.after_finding(target="ex.com", endpoint="/api/x",
                                   vulnerability_class="idor",
                                   signals={"object_reference_guessable": True},
                                   validation_state="confirmed")
        self.eng.after_triage(finding_id=d["finding_id"], feedback_type="accepted")
        self.eng.record_finding(target="ex.com", vuln_class="ssrf",
                                title="ssrf via logo", signals={"ssrf_metadata": True})

    def test_export_is_deterministic(self):
        self._seed()
        self.assertEqual(self.eng.export_jsonl(), self.eng.export_jsonl())

    def test_round_trip_identical(self):
        self._seed()
        dump = self.eng.export_jsonl()
        tmp2 = Path(tempfile.mkdtemp(prefix="le4_rt_"))
        try:
            eng2 = le.LearningEngine(root=tmp2)
            eng2.init_db()
            eng2.import_jsonl(dump)
            self.assertEqual(eng2.export_jsonl(), dump)
            eng2.db.close()
        finally:
            shutil.rmtree(tmp2, ignore_errors=True)

    def test_import_is_idempotent(self):
        self._seed()
        dump = self.eng.export_jsonl()
        counts = self.eng.import_jsonl(dump)  # re-import into same DB
        self.assertEqual(counts["finding"]["inserted"], 0)
        self.assertGreaterEqual(counts["finding"]["skipped"], 1)
        self.assertEqual(self.eng.export_jsonl(), dump)


# --- 5. Backup / restore ----------------------------------------------------
class TestBackupRestore(unittest.TestCase):
    def test_backup_created_on_schema_mismatch(self):
        tmp = Path(tempfile.mkdtemp(prefix="le4_bk_"))
        try:
            dbfile = tmp / "m.db"
            conn = sqlite3.connect(str(dbfile))
            for stmt in schema_mod._V1_0_0:
                conn.execute(stmt)
            conn.execute("INSERT OR REPLACE INTO meta VALUES ('schema_version','1.0.0')")
            conn.commit()
            conn.close()

            db = Database(dbfile)
            db.init_schema()  # mismatch 1.0.0 -> current triggers backup
            self.assertIsNotNone(db.last_backup)
            self.assertTrue(db.last_backup.exists())
            # Backup carries the old version; naming keeps it under the db-* ignore.
            self.assertIn("-bak-1.0.0-", db.last_backup.name)
            db.close()
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_no_backup_on_fresh_db(self):
        tmp = Path(tempfile.mkdtemp(prefix="le4_fresh_"))
        try:
            db = Database(tmp / "fresh.db")
            db.init_schema()
            self.assertIsNone(db.last_backup)
            db.close()
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_restore_recovers_backup_content(self):
        tmp = Path(tempfile.mkdtemp(prefix="le4_rs_"))
        try:
            eng = le.LearningEngine(root=tmp)
            eng.init_db()
            eng.record_finding(target="ex.com", vuln_class="xss",
                               title="only finding", signals={"reflection": True})
            backup = eng.backup_db()
            # Wipe findings, then restore.
            eng.db.execute("DELETE FROM findings")
            eng.db.commit()
            self.assertEqual(eng.stats()["findings"], 0)
            eng.db.close()
            eng.db = None

            dbpath = le.LearningEngine(root=tmp).db_path
            Database.restore(backup, dbpath)
            eng2 = le.LearningEngine(root=tmp)
            eng2.init_db()
            self.assertEqual(eng2.stats()["findings"], 1)
            eng2.db.close()
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


# --- 6. Invariants ----------------------------------------------------------
class TestInvariants(_Tmp):
    def test_score_always_in_unit_interval(self):
        for signals in ({}, None, {"rce": True},
                        {k: True for k in ("rce", "auth_bypass", "sql_injection",
                                           "pii_exposure", "ssrf_metadata")}):
            out = self.eng.score(signals)
            self.assertGreaterEqual(out["score"], 0.0)
            self.assertLessEqual(out["score"], 1.0)

    def test_unknown_signals_ignored_by_score(self):
        known = self.eng.score({"rce": True})["score"]
        with_noise = self.eng.score({"rce": True, "totally_made_up_signal": True,
                                     "another_unknown": 123})["score"]
        self.assertEqual(known, with_noise)
        self.assertNotIn("totally_made_up_signal",
                         self.eng.score({"totally_made_up_signal": True})["matched"])

    def test_after_triage_records_only_that_finding(self):
        # No session-level aggregation: triaging one finding must not create or
        # alter findings, and calibration must touch only that finding's signals.
        d1 = self.eng.after_finding(target="t", endpoint="/e1", vulnerability_class="xss",
                                    signals={"reflection": True}, validation_state="confirmed")
        self.eng.after_finding(target="t", endpoint="/e2", vulnerability_class="ssrf",
                               signals={"ssrf_metadata": True}, validation_state="confirmed")
        findings_before = self.eng.stats()["findings"]
        self.eng.after_triage(finding_id=d1["finding_id"], feedback_type="false_positive")
        self.assertEqual(self.eng.stats()["findings"], findings_before)
        # Only reflection got a tuning row; ssrf_metadata (other finding) did not.
        tuned = {r["signal"] for r in self.eng._db().rows("SELECT signal FROM tuning")}
        self.assertIn("reflection", tuned)
        self.assertNotIn("ssrf_metadata", tuned)

    def test_unverified_triage_does_not_move_weights(self):
        d = self.eng.after_finding(target="t", endpoint="/e", vulnerability_class="xss",
                                   signals={"reflection": True}, validation_state="lead")
        self.eng.after_triage(finding_id=d["finding_id"], feedback_type="informational")
        tuned = self.eng._db().rows("SELECT signal FROM tuning")
        self.assertEqual(tuned, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
