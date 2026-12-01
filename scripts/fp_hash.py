#!/usr/bin/env python3
"""fp_hash.py — compute a false-positive signature and check the FP DB.

Signature = SHA256(status:body-length:body-substring)[:8], matching the format
documented in memory/FALSE_POSITIVE_DB.md. The body-substring is a stable
64-char slice from the middle of the noise-normalized body (timestamps / CSRF
tokens / session ids stripped) so the hash is reproducible across captures.

If the signature already appears in the FP DB it is a KNOWN false positive:
print the match and exit non-zero (so a pipeline halts promotion).

Exit: 0 unknown (safe to proceed), 1 known FP, 3 missing input file.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.operator_lib import parse_http, stable_substring  # noqa: E402

DEFAULT_FP_DB = ROOT / "memory" / "FALSE_POSITIVE_DB.md"


def compute_signature(status: int | str, body: str) -> str:
    sub = stable_substring(body, 64)
    basis = f"{status}:{len(body)}:{sub}"
    return hashlib.sha256(basis.encode("utf-8")).hexdigest()[:8]


def fp_db_hashes(db_path: Path) -> set[str]:
    """All 8-hex signature hashes recorded in the FP DB (ignores the '—' placeholder)."""
    if not db_path.exists():
        return set()
    text = db_path.read_text(encoding="utf-8")
    # 8 hex chars that appear as a standalone token (table cell or inline).
    return {m.lower() for m in re.findall(r"(?<![0-9a-fA-F])[0-9a-fA-F]{8}(?![0-9a-fA-F])", text)
            if re.fullmatch(r"[0-9a-fA-F]{8}", m)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Compute FP signature + check the FP DB")
    ap.add_argument("response", nargs="?", help="attack response file (raw HTTP or body); omit to read stdin")
    ap.add_argument("--status", type=int, help="override status code")
    ap.add_argument("--fp-db", default=str(DEFAULT_FP_DB), help="path to FALSE_POSITIVE_DB.md")
    args = ap.parse_args(argv)

    if args.response:
        p = Path(args.response)
        if not p.exists():
            print(f"file not found: {args.response}", file=sys.stderr)
            return 3
        raw = p.read_text(encoding="utf-8")
    else:
        raw = sys.stdin.read()

    msg = parse_http(raw)
    status = args.status if args.status is not None else (msg.status if msg.status is not None else 0)
    body = msg.body if (msg.start_line or msg.headers) else raw

    sig = compute_signature(status, body)
    known = fp_db_hashes(Path(args.fp_db))
    is_fp = sig in known

    print(json.dumps({
        "signature": sig,
        "status": status,
        "body_length": len(body),
        "known_fp": is_fp,
        "fp_db": args.fp_db,
    }, indent=2))
    return 1 if is_fp else 0


if __name__ == "__main__":
    raise SystemExit(main())
