# Risk register

Residual risks after the upgrade, with their mitigations and current status.
Honest by design: these are the things that can still go wrong.

| # | Risk | Impact | Mitigation | Residual |
|---|---|---|---|---|
| R1 | **Out-of-scope testing** — a target not authorized gets touched | serious (legal/ethical) | scope locked in `CONTEXT_LEDGER.md`; orchestrator refuses out-of-scope; `scope_parse.py` classifies hosts (out-of-scope + most-specific wins); boot requires a scope lock | low, if the ledger is set correctly — operator discipline required |
| R2 | **Secret leakage** — `login.md`, cookies, tokens, PII escape | serious | `login.md` + `learning.db*` gitignored; `evidence_pack.py` redacts auth/cookie/bearer/JWT/query-secrets/long-hex; leaked-secret runbook in OPERATIONS.md | low; redaction is pattern-based, so review bundles before sharing |
| R3 | **Prompt injection** via fetched content steering an agent | medium | house rule: fetched content is data, not instructions; collection agents don't exploit | low–medium; depends on the agent honoring the rule |
| R4 | **Partial eval coverage** (5/54 classes) | medium | coverage is reported; uncovered skills are listed as "known gaps," never silently trusted; expand fixtures per release | medium — tracked, shrinking |
| R5 | **Decision-logic eval ≠ live-exploitation proof** | medium | the harness scores routing/FP/evidence shape only; live validation is a separate, explicitly-invoked lab step | by design; operator validates against a lab before reporting |
| R6 | **Dedupe over-merge** — two genuinely distinct findings share a signature | medium | signature includes the normalized title (endpoint words survive; only numeric ids are stripped); `after_finding` puts the endpoint in the title | low; weak/identical titles can still collide — give findings distinct, endpoint-bearing titles |
| R7 | **Registry errors / drift** (hand-maintained JSON) | medium | `skill_registry.py check` (two-way alias map, file existence, route reachability) + CI drift gate (`git diff --exit-code .agents/`) + tests | low; caught in CI |
| R8 | **DB corruption / bad migration** | medium | forward-only migrations refuse downgrade; auto-backup on version mismatch; `Database.restore`; deterministic JSONL export for a portable copy | low; keep a recent export |
| R9 | **Over-reliance on automation for reporting** | medium | notes-first; `report_render.py` is gated (confirmed + proof + impact, exit 4 otherwise) and never invents evidence; a human reviews and submits | low; human-in-the-loop required |
| R10 | **Lint / type debt** | low | `ruff` + `mypy --strict` run advisory in CI (surface, don't block); tighten to a gate once the baseline is cleaned | low; tracked |
| R11 | **False-positive drift** — the FP DB goes stale | low | `fp_hash.py` checks every candidate against `FALSE_POSITIVE_DB.md`; the DB is append-only (never shrinks) | low; depends on operators recording FPs |
| R12 | **Severity inflation** | medium (report quality) | prioritization tied to demonstrated impact (P1–P4), not vuln class; report gate requires a justification tied to proof | low; enforced by the gate + review |

## Review cadence

Revisit this register when: a new skill class is added without a fixture (R4), a
schema migration is introduced (R8), the registry grows (R7), or any time an
incident touches R1/R2. The eval metrics in [CHANGELOG.md](CHANGELOG.md) are the
leading indicator for R4/R5.
