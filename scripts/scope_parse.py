#!/usr/bin/env python3
"""scope_parse.py — turn a program policy into scope-ledger rows.

Input: a program policy in JSON or YAML:

    program: Acme BBP
    in_scope:
      - "*.acme.com"
      - { asset: "api.acme.com", type: api }
    out_of_scope:
      - "blog.acme.com"
      - "*.partner.acme.com"

Output: one ledger row per declared asset (asset | type | scope | source), plus
a `decide` mode that classifies an arbitrary host against the policy (out-of-
scope wins; longest/most-specific match wins). Default output is JSON; use
--format ledger for pipe-delimited rows ready to paste into CONTEXT_LEDGER.md.

Exit: 0 ok, 2 bad policy / arguments, 3 missing file.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def load_policy(text: str) -> dict:
    text = text.strip()
    if not text:
        raise ValueError("empty policy")
    if text[0] in "{[":
        return json.loads(text)
    try:
        import yaml  # type: ignore
    except ImportError as exc:  # pragma: no cover
        raise SystemExit("scope_parse needs PyYAML for YAML policies "
                         "(or pass JSON); pip install -r requirements.txt") from exc
    return yaml.safe_load(text)


def _entry_asset(entry) -> tuple[str, str]:
    """Normalize a scope entry to (asset, type)."""
    if isinstance(entry, dict):
        asset = str(entry.get("asset") or entry.get("host") or entry.get("url") or "").strip()
        etype = str(entry.get("type") or _infer_type(asset)).strip()
    else:
        asset = str(entry).strip()
        etype = _infer_type(asset)
    return asset, etype


def _infer_type(asset: str) -> str:
    a = asset.lower()
    if a.startswith("http://") or a.startswith("https://"):
        return "url"
    if a.startswith("*."):
        return "wildcard"
    if "/" in a:
        return "path"
    return "domain"


def rows(policy: dict) -> list[dict]:
    program = str(policy.get("program") or policy.get("name") or "unknown")
    out: list[dict] = []
    for scope_key, scope in (("in_scope", "in"), ("out_of_scope", "out")):
        for entry in (policy.get(scope_key) or []):
            asset, etype = _entry_asset(entry)
            if not asset:
                continue
            out.append({"asset": asset, "type": etype, "scope": scope, "program": program})
    return out


def _host(asset: str) -> str:
    a = asset.lower().strip()
    for pfx in ("https://", "http://"):
        if a.startswith(pfx):
            a = a[len(pfx):]
    return a.split("/", 1)[0]


def _matches(pattern: str, host: str) -> int:
    """Return match specificity (len of matched pattern) or 0 if no match.
    '*.x.com' matches any subdomain of x.com; exact matches exact."""
    p = _host(pattern)
    h = _host(host)
    if p.startswith("*."):
        suffix = p[1:]  # ".x.com"
        if h.endswith(suffix) and h != suffix[1:]:
            return len(p)
        return 0
    return len(p) if h == p else 0


def decide(policy: dict, host: str) -> dict:
    """Classify a host. Out-of-scope wins ties; most specific match wins."""
    best_in = max((_matches(_entry_asset(e)[0], host)
                   for e in (policy.get("in_scope") or [])), default=0)
    best_out = max((_matches(_entry_asset(e)[0], host)
                    for e in (policy.get("out_of_scope") or [])), default=0)
    if best_out and best_out >= best_in:
        verdict = "out"
    elif best_in:
        verdict = "in"
    else:
        verdict = "unknown"
    return {"host": host, "scope": verdict, "in_match": best_in, "out_match": best_out}


def render_ledger(rows_: list[dict]) -> str:
    lines = ["asset | type | scope | program"]
    for r in rows_:
        lines.append(f"{r['asset']} | {r['type']} | {r['scope']} | {r['program']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Parse a program policy into scope rows")
    ap.add_argument("policy", help="policy file (JSON or YAML)")
    ap.add_argument("--format", choices=["json", "ledger"], default="json")
    ap.add_argument("--decide", metavar="HOST", help="classify a single host and exit")
    args = ap.parse_args(argv)

    p = Path(args.policy)
    if not p.exists():
        print(f"file not found: {args.policy}", file=sys.stderr)
        return 3
    try:
        policy = load_policy(p.read_text(encoding="utf-8"))
    except (ValueError, json.JSONDecodeError) as exc:
        print(f"bad policy: {exc}", file=sys.stderr)
        return 2

    if args.decide:
        print(json.dumps(decide(policy, args.decide), indent=2))
        return 0

    parsed = rows(policy)
    if args.format == "ledger":
        print(render_ledger(parsed))
    else:
        print(json.dumps({"program": policy.get("program", "unknown"), "rows": parsed}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
