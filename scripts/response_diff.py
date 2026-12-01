#!/usr/bin/env python3
"""response_diff.py — score a baseline vs attack response pair (0-4).

Applies noise filters (timestamps, CSRF tokens, cache headers, session ids)
before comparing, so volatile content does not inflate the score. Output is
JSON. This is a *diff scorer*, not a vulnerability oracle — it says how much the
attack changed the response, which a human/orchestrator then interprets.

Score rubric (0-4):
  0  no substantive difference after noise removal
  1  minor body change, same status
  2  status changed, OR a substantial body change
  3  status change AND substantial body change (new content surfaced)
  4  auth/escalation shape: baseline denied (401/403/404) but attack 200,
     or attack body is substantially larger and status is 200

Exit code is always 0 (it is a measurement); errors on missing files -> 3.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.operator_lib import HttpMessage, normalized_body, parse_http  # noqa: E402

SUBSTANTIAL_RATIO = 0.10   # >=10% length change after normalization
SUBSTANTIAL_ABS = 64       # or >=64 chars changed


def _read(path: str) -> str:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(path)
    return p.read_text(encoding="utf-8")


def _body_change(base: str, attack: str) -> tuple[bool, int, float]:
    delta = abs(len(attack) - len(base))
    ratio = delta / max(1, len(base))
    substantial = delta >= SUBSTANTIAL_ABS or ratio >= SUBSTANTIAL_RATIO
    # Equal length but different content also counts as substantial.
    if not substantial and len(base) == len(attack) and base != attack:
        diff_chars = sum(1 for a, b in zip(base, attack) if a != b)
        substantial = diff_chars >= SUBSTANTIAL_ABS
        delta = diff_chars
    return substantial, delta, round(ratio, 4)


def diff(baseline: HttpMessage, attack: HttpMessage) -> dict:
    nb = normalized_body(baseline)
    na = normalized_body(attack)
    sb, sa = baseline.status, attack.status
    status_changed = (sb is not None and sa is not None and sb != sa)
    substantial, delta, ratio = _body_change(nb, na)

    denied = {401, 403, 404}
    auth_shape = (sb in denied and sa == 200)
    bigger_200 = (sa == 200 and len(na) - len(nb) >= SUBSTANTIAL_ABS)

    if auth_shape or bigger_200:
        score = 4
    elif status_changed and substantial:
        score = 3
    elif status_changed or substantial:
        score = 2
    elif nb != na:
        score = 1
    else:
        score = 0

    return {
        "score": score,
        "status_baseline": sb,
        "status_attack": sa,
        "status_changed": status_changed,
        "normalized_len_baseline": len(nb),
        "normalized_len_attack": len(na),
        "body_change_substantial": substantial,
        "body_delta": delta,
        "body_ratio": ratio,
        "auth_escalation_shape": auth_shape,
        "filters_applied": [
            "http_date", "iso_timestamp", "epoch", "csrf_token",
            "hidden_token", "session_id",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Score a baseline vs attack response pair (0-4)")
    ap.add_argument("baseline", help="path to baseline response (raw HTTP or body)")
    ap.add_argument("attack", help="path to attack response (raw HTTP or body)")
    ap.add_argument("--indent", type=int, default=2)
    args = ap.parse_args(argv)

    try:
        base = parse_http(_read(args.baseline))
        atk = parse_http(_read(args.attack))
    except FileNotFoundError as exc:
        print(f"file not found: {exc}", file=sys.stderr)
        return 3

    print(json.dumps(diff(base, atk), indent=args.indent))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
