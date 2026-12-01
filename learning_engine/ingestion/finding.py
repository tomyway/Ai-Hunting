"""Finding ingestion: normalize + persist findings."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from ..core.storage import Database
from ..core.validation import (
    canonical_signature,
    normalize_finding_id,
    normalize_target,
    normalize_vuln_class,
    validate_confidence,
    validate_severity,
    validate_signals,
)


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def new_finding_id() -> str:
    return f"f-{uuid.uuid4().hex[:12]}"


def normalize_finding(
    *,
    target: str,
    vuln_class: str,
    title: str,
    severity: str = "medium",
    confidence: float = 0.5,
    evidence: str | None = None,
    signals: dict | None = None,
    source: str | None = None,
    finding_id: str | None = None,
) -> dict:
    norm_signals = validate_signals(signals)
    norm_target = normalize_target(target)
    norm_class = normalize_vuln_class(vuln_class)
    norm_title = str(title).strip() or "untitled finding"
    doc = {
        "finding_id": normalize_finding_id(finding_id or new_finding_id()),
        "target": norm_target,
        "vuln_class": norm_class,
        "title": norm_title,
        "severity": validate_severity(severity),
        "confidence": validate_confidence(confidence),
        "evidence": evidence,
        "signals": norm_signals,
        "source": source,
        "signature": canonical_signature(norm_target, norm_class, norm_title, norm_signals),
        "created_at": _now(),
    }
    return doc


def persist_finding(db: Database, doc: dict) -> dict:
    # Exact id match: already ingested under this id.
    row = db.one("SELECT finding_id FROM findings WHERE finding_id = ?", (doc["finding_id"],))
    if row:
        return {**doc, "status": "existing"}
    # Dedupe by canonical signature: return the existing finding rather than
    # inserting a near-identical duplicate.
    dup = db.one(
        "SELECT finding_id FROM findings WHERE signature = ? ORDER BY id LIMIT 1",
        (doc["signature"],),
    )
    if dup:
        return {**doc, "finding_id": dup["finding_id"], "status": "duplicate"}
    db.execute(
        """
        INSERT INTO findings
            (finding_id, target, vuln_class, title, severity, confidence,
             evidence, signals, source, signature, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            doc["finding_id"],
            doc["target"],
            doc["vuln_class"],
            doc["title"],
            doc["severity"],
            doc["confidence"],
            doc["evidence"],
            json.dumps(doc["signals"]),
            doc["source"],
            doc["signature"],
            doc["created_at"],
        ),
    )
    db.commit()
    return {**doc, "status": "new"}