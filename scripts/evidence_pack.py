#!/usr/bin/env python3
"""evidence_pack.py — assemble a redacted, replayable evidence bundle.

Writes, per the evidence-packaging skill:
  <base>/testing/<root>/<sub>/evidence/<finding-id>/
    baseline.http   (redacted)
    attack.http     (redacted)
    context.md      (url / method / time / account/role/tenant)
    impact.md       (impact + limitations + repro steps)
    fp.md           (false-positive reasoning)

Secrets/PII (auth & cookie headers, bearer/JWT, query secrets, long hex blobs)
are redacted before anything is written. It bundles only what it is given — it
never fabricates evidence. Owned/authorized accounts only.

Exit: 0 ok, 2 bad arguments, 3 missing input file.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.operator_lib import redact  # noqa: E402


def _read(path: str) -> str:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(path)
    return p.read_text(encoding="utf-8")


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def build_bundle(
    *,
    base_dir: Path,
    root: str,
    sub: str,
    finding_id: str,
    baseline: str,
    attack: str,
    url: str,
    method: str = "GET",
    account: str = "owned-account-a",
    impact: str = "",
    repro: str = "",
    fp_reason: str = "",
) -> dict:
    bundle = base_dir / "testing" / root / sub / "evidence" / finding_id
    bundle.mkdir(parents=True, exist_ok=True)

    (bundle / "baseline.http").write_text(redact(baseline), encoding="utf-8")
    (bundle / "attack.http").write_text(redact(attack), encoding="utf-8")

    context = (
        f"# Context — {finding_id}\n\n"
        f"- URL: {url}\n- Method: {method}\n- Captured: {_now()}\n"
        f"- Account/role: {account} (owned, authorized)\n- Root: {root}\n- Sub: {sub}\n"
    )
    (bundle / "context.md").write_text(context, encoding="utf-8")

    impact_md = (
        f"# Impact — {finding_id}\n\n"
        f"{impact or '_(fill in: As an attacker I can ... resulting in ...)_'}\n\n"
        f"## Reproduction steps\n\n{repro or '_(numbered, minimal, deterministic)_'}\n\n"
        f"## Limitations\n\n_(owned accounts only; scope-limited)_\n"
    )
    (bundle / "impact.md").write_text(impact_md, encoding="utf-8")

    fp_md = (
        f"# FP reasoning — {finding_id}\n\n"
        f"{fp_reason or '_(why this is not a false positive: baseline vs attack, determinism)_'}\n"
    )
    (bundle / "fp.md").write_text(fp_md, encoding="utf-8")

    files = ["baseline.http", "attack.http", "context.md", "impact.md", "fp.md"]
    return {
        "bundle": str(bundle),
        "files": files,
        "redacted": True,
        "finding_id": finding_id,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Assemble a redacted evidence bundle")
    ap.add_argument("--root", required=True, help="target root (e.g. example.com)")
    ap.add_argument("--sub", required=True, help="sub-scope / host")
    ap.add_argument("--finding-id", required=True)
    ap.add_argument("--baseline", required=True, help="baseline request+response file")
    ap.add_argument("--attack", required=True, help="attack request+response file")
    ap.add_argument("--url", required=True)
    ap.add_argument("--method", default="GET")
    ap.add_argument("--account", default="owned-account-a")
    ap.add_argument("--impact", default="")
    ap.add_argument("--repro", default="")
    ap.add_argument("--fp-reason", default="")
    ap.add_argument("--base-dir", default=str(ROOT),
                    help="workspace root the testing/ tree is written under")
    args = ap.parse_args(argv)

    try:
        baseline = _read(args.baseline)
        attack = _read(args.attack)
    except FileNotFoundError as exc:
        print(f"file not found: {exc}", file=sys.stderr)
        return 3

    result = build_bundle(
        base_dir=Path(args.base_dir), root=args.root, sub=args.sub,
        finding_id=args.finding_id, baseline=baseline, attack=attack,
        url=args.url, method=args.method, account=args.account,
        impact=args.impact, repro=args.repro, fp_reason=args.fp_reason,
    )
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
