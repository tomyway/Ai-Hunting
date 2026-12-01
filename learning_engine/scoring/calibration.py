"""Triage-driven calibration of signal weights.

Each triage verdict on a finding nudges the weights of *that finding's* signals
within a bounded band of their base weight. There is NO session-level
aggregation here — calibration is strictly per-finding, driven by its own
signals and verdict (Phase 4 invariant).

Adjusted weight = clamp(base * factor, 0, MAX_SIGNAL_WEIGHT), where factor moves
between CALIBRATION_MIN_FACTOR and CALIBRATION_MAX_FACTOR with the signal's
confirmed / (confirmed + false_positive) precision. Weights never leave bounds.
"""

from __future__ import annotations

from datetime import datetime, timezone

from ..core.config import (
    CALIBRATION_MAX_FACTOR,
    CALIBRATION_MIN_FACTOR,
    MAX_SIGNAL_WEIGHT,
)
from ..core.storage import Database


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _factor(confirmed: int, false_positive: int) -> float:
    n = confirmed + false_positive
    if n == 0:
        return 1.0
    precision = confirmed / n
    span = CALIBRATION_MAX_FACTOR - CALIBRATION_MIN_FACTOR
    return CALIBRATION_MIN_FACTOR + precision * span


def _adjust(base: float, confirmed: int, false_positive: int) -> float:
    return max(0.0, min(MAX_SIGNAL_WEIGHT, base * _factor(confirmed, false_positive)))


def record_outcome(
    db: Database, signals: dict | None, verdict: str, base_weights: dict[str, float]
) -> dict[str, float]:
    """Update per-signal tuning from one finding's signals + its triage verdict.

    Only 'confirmed' and 'false_positive' verdicts move weights; anything else
    (e.g. 'unverified') is ignored. Returns the adjusted weights touched.
    """
    verdict = str(verdict or "").strip().lower()
    if verdict not in ("confirmed", "false_positive"):
        return {}
    touched: dict[str, float] = {}
    for key in (signals or {}):
        k = str(key).strip().lower()
        if not k:
            continue
        base = float(base_weights.get(k, 0.0))
        row = db.one(
            "SELECT confirmed, false_positive FROM tuning WHERE signal = ?", (k,)
        )
        confirmed = row["confirmed"] if row else 0
        false_positive = row["false_positive"] if row else 0
        if verdict == "confirmed":
            confirmed += 1
        else:
            false_positive += 1
        adjusted = _adjust(base, confirmed, false_positive)
        db.execute(
            """
            INSERT INTO tuning (signal, base_weight, adjusted_weight,
                                confirmed, false_positive, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(signal) DO UPDATE SET
                base_weight=excluded.base_weight,
                adjusted_weight=excluded.adjusted_weight,
                confirmed=excluded.confirmed,
                false_positive=excluded.false_positive,
                updated_at=excluded.updated_at
            """,
            (k, base, adjusted, confirmed, false_positive, _now()),
        )
        touched[k] = adjusted
    db.commit()
    return touched


def calibrated_weights(db: Database, base_weights: dict[str, float]) -> dict[str, float]:
    """Base weights overlaid with any calibrated adjustments, all in bounds."""
    out = {k: max(0.0, min(MAX_SIGNAL_WEIGHT, float(v))) for k, v in base_weights.items()}
    try:
        rows = db.rows("SELECT signal, adjusted_weight FROM tuning")
    except Exception:  # noqa: BLE001 - tuning table may not exist on older DBs
        return out
    for r in rows:
        out[r["signal"]] = max(0.0, min(MAX_SIGNAL_WEIGHT, float(r["adjusted_weight"])))
    return out
