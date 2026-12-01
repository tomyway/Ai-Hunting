---
id: evidence-packaging
name: Evidence Packaging
phase: recon
severity: info
aliases: [evidence-packaging, evidence-pack, poc-packaging]
tags: [reporting, evidence, poc, hygiene]
---

# Evidence Packaging

## When to use / when not to
Use when a finding reaches CONFIRMED and (only on explicit user request) a report/PoC is
needed. It assembles the minimal, reproducible, redacted evidence bundle. **Do not**
generate PoCs or packages speculatively — notes-first; packaging happens on request.

## Attack model
- **Asset:** n/a — this is a hygiene/output skill.
- **Authority decision:** n/a.
- **Attacker input:** n/a.
- **Expected proof:** a complete, redacted evidence folder a triager can replay.

## Quick checks (safe, read-only first)
1. Confirm the finding passed the FP gate and has a raw baseline + attack request/response pair.
2. Verify reproduction steps are minimal and deterministic (2x replay).
3. Confirm all accounts/objects used are owned/authorized.
4. Redact secrets before anything leaves the workspace.

## Packaging checklist (what the bundle must contain)
| Item | Detail | Safe? |
|---|---|---|
| Baseline pair | raw request + response (headers+body) | Yes (redacted) |
| Attack pair | raw request + response proving the effect | Yes (redacted) |
| Context | URL, method, timestamp, account/role/tenant | Yes |
| State proof | before/after for any write | Yes |
| Impact statement | "As an attacker I can ... resulting in ..." | Yes |
| FP reasoning | why it is not a false positive | Yes |
| Redaction | cookies/tokens/PII stripped | **Required** |

## Bundle layout (per finding)
`testing/<root>/<sub>/evidence/<finding-id>/` containing:
`baseline.http`, `attack.http`, `context.md` (URL/method/time/accounts),
`impact.md` (impact + limitations + repro steps), `fp.md` (FP reasoning),
optional `screenshots/` (support only). Mirror raw pairs in `requests/`/`responses/`.

## False-positive traps (packaging errors)
- Shipping a screenshot as the only proof (need the raw request/response pair).
- Leaving a cookie/token/PII unredacted.
- Non-deterministic repro steps (works once, not twice).
- Evidence written to project root instead of the target workspace.

## Stop conditions
Package only CONFIRMED/REPORTABLE findings, only on user request. Never fabricate or
embellish evidence. If any required item is missing, it is a lead, not a report.

## Chain opportunities
Feeds [[report-writing]] and the `/report` command; pairs with the FP gate and the
evidence standard in AGENTS.md §8.

## References
- AGENTS.md §8 (Evidence Standard); prioritization.md verification sections.
- OWASP WSTG reporting guidance; NIST SP 800-115 (test documentation, public domain).

## Related skills
- [[report-writing]]
- [[master-bugbounty-rules]]
