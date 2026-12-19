"""Deterministic JSONL export / import for the learning-engine DB.

Export writes one JSON object per line, each tagged with a "type". Rows are
emitted in a stable sort order so two exports of the same logical content are
byte-identical. Import is idempotent: a finding whose finding_id already exists
is skipped, so re-importing an export is a no-op and round-trips exactly.
"""

from __future__ import annotations

import json

from .storage import Database

# (type, table, columns, ORDER BY) — order chosen so FK parents import first.
_TABLES = [
    ("finding", "findings",
     ["finding_id", "target", "vuln_class", "title", "severity", "confidence",
      "evidence", "signals", "source", "signature", "created_at"],
     "finding_id"),
    ("triage", "triage",
     ["finding_id", "verdict", "reason", "reviewer", "created_at"],
     "finding_id, created_at, id"),
    ("lesson", "lessons",
     ["vuln_class", "lesson", "source", "support", "created_at"],
     "vuln_class, lesson"),
    ("pattern", "patterns",
     ["pattern", "description", "fp_rate", "sample_size", "updated_at"],
     "pattern"),
    ("tuning", "tuning",
     ["signal", "base_weight", "adjusted_weight", "confirmed",
      "false_positive", "updated_at"],
     "signal"),
]


def export_jsonl(db: Database) -> str:
    """Return the DB content as deterministic JSONL (findings, triage, lessons,
    patterns, tuning). Keys are sorted within each line for byte-stability."""
    lines: list[str] = []
    for rtype, table, cols, order in _TABLES:
        try:
            rows = db.rows(f"SELECT {', '.join(cols)} FROM {table} ORDER BY {order}")
        except Exception:  # noqa: BLE001 - table may be absent on an old DB
            continue
        for row in rows:
            rec = {"type": rtype, **{c: row[c] for c in cols}}
            lines.append(json.dumps(rec, sort_keys=True, ensure_ascii=False))
    return "\n".join(lines) + ("\n" if lines else "")


def import_jsonl(db: Database, text: str) -> dict:
    """Import JSONL produced by export_jsonl. Idempotent: existing findings
    (by finding_id) are left untouched; triage/lesson/pattern/tuning rows are
    inserted. Returns per-type counts of rows inserted vs skipped."""
    counts = {t[0]: {"inserted": 0, "skipped": 0} for t in _TABLES}
    # Parse first so a malformed line fails before any write.
    records = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        records.append(json.loads(line))

    # Stable import order matching _TABLES (parents before children).
    type_order = {t[0]: i for i, t in enumerate(_TABLES)}
    records.sort(key=lambda r: (type_order.get(r.get("type"), 99),
                                json.dumps(r, sort_keys=True)))

    for rec in records:
        rtype = rec.get("type")
        if rtype == "finding":
            exists = db.one(
                "SELECT finding_id FROM findings WHERE finding_id = ?",
                (rec["finding_id"],),
            )
            if exists:
                counts[rtype]["skipped"] += 1
                continue
            db.execute(
                """INSERT INTO findings
                   (finding_id, target, vuln_class, title, severity, confidence,
                    evidence, signals, source, signature, created_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                (rec["finding_id"], rec["target"], rec["vuln_class"], rec["title"],
                 rec["severity"], rec["confidence"], rec["evidence"], rec["signals"],
                 rec["source"], rec.get("signature"), rec["created_at"]),
            )
            counts[rtype]["inserted"] += 1
        elif rtype == "triage":
            # Append-only events, but an identical event already present is a
            # no-op so re-importing an export round-trips exactly.
            dup = db.one(
                """SELECT id FROM triage WHERE finding_id=? AND verdict=?
                   AND IFNULL(reason,'')=IFNULL(?, '') AND IFNULL(reviewer,'')=IFNULL(?, '')
                   AND created_at=?""",
                (rec["finding_id"], rec["verdict"], rec["reason"],
                 rec["reviewer"], rec["created_at"]),
            )
            if dup:
                counts[rtype]["skipped"] += 1
                continue
            db.execute(
                """INSERT INTO triage (finding_id, verdict, reason, reviewer, created_at)
                   VALUES (?,?,?,?,?)""",
                (rec["finding_id"], rec["verdict"], rec["reason"],
                 rec["reviewer"], rec["created_at"]),
            )
            counts[rtype]["inserted"] += 1
        elif rtype == "lesson":
            dup = db.one(
                "SELECT id FROM lessons WHERE vuln_class=? AND lesson=? AND created_at=?",
                (rec["vuln_class"], rec["lesson"], rec["created_at"]),
            )
            if dup:
                counts[rtype]["skipped"] += 1
                continue
            db.execute(
                """INSERT INTO lessons (vuln_class, lesson, source, support, created_at)
                   VALUES (?,?,?,?,?)""",
                (rec["vuln_class"], rec["lesson"], rec["source"],
                 rec["support"], rec["created_at"]),
            )
            counts[rtype]["inserted"] += 1
        elif rtype == "pattern":
            dup = db.one(
                "SELECT id FROM patterns WHERE pattern=? AND updated_at=?",
                (rec["pattern"], rec["updated_at"]),
            )
            if dup:
                counts[rtype]["skipped"] += 1
                continue
            db.execute(
                """INSERT INTO patterns (pattern, description, fp_rate, sample_size, updated_at)
                   VALUES (?,?,?,?,?)""",
                (rec["pattern"], rec["description"], rec["fp_rate"],
                 rec["sample_size"], rec["updated_at"]),
            )
            counts[rtype]["inserted"] += 1
        elif rtype == "tuning":
            db.execute(
                """INSERT INTO tuning (signal, base_weight, adjusted_weight,
                                       confirmed, false_positive, updated_at)
                   VALUES (?,?,?,?,?,?)
                   ON CONFLICT(signal) DO NOTHING""",
                (rec["signal"], rec["base_weight"], rec["adjusted_weight"],
                 rec["confirmed"], rec["false_positive"], rec["updated_at"]),
            )
            counts[rtype]["inserted"] += 1
    db.commit()
    return counts
