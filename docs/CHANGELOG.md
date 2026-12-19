# Changelog — platform upgrade

Before/after metrics for the 7-phase, reference-grade upgrade. Baseline is the
repo at the Phase 0 audit ([OPERATIONS.md](OPERATIONS.md),
`/mnt/project-files/ai-hunting-setup/AUDIT.md`); the prompt's assumed baseline
was ahead of reality — all four of its "already fixed" items were open bugs.

## Headline metrics

| Metric | Before | After |
|---|---|---|
| Skills | 20 | 54 |
| Routes | 15 | 22 |
| Aliases | 79 | 190 |
| Test suite | 81 passing (6 failing on clean clone) | 160 passing |
| Clean-clone preflight | **FAILED** (missing runtime dirs) | **OK** (self-heals) |
| Eval harness | none | precision 1.00 · recall 1.00 · FP 0.00 · coverage 5/54 |
| Learning-engine schema | 1.0.0, no migration runner | 1.1.0, forward-only migrations + backup |
| Operator CLIs | none | 5 (diff, fp-hash, evidence, scope, report) |
| CI | 2 single-OS workflows | Ubuntu+Windows × py3.12/3.13 matrix + drift/coverage/lint |

## By phase

### Phase 1 — boot & orchestration correctness
- `ensure_runtime_dirs()` self-heal in preflight → clean-clone / CI boot goes
  from RED to green; 6 failing tests fixed.
- `orchestrator.md` rewritten: it owns **all** exploitation and validation and
  spawns 5 collection sub-agents (was self-contradictory vs `AGENTS.md §9`).
- `hunt.md` Step 0 made conditional on `login.md` instead of a hard block.

### Phase 2 — skills 20 → 54
- Added 34 playbooks (injection, edge, identity, authz, discovery, cloud, AI,
  mobile, reporting), all 10-section, safe-first, cited.
- Closed audit **A6**: `prioritization.md` now references only canonical
  registry ids (was pointing at non-resolving placeholder names).
- `full` route covers all skills; every skill route-reachable; ceiling 60.

### Phase 3 — evaluation harness
- `evals/` + `scripts/eval_harness.py`: offline decision-logic eval over static
  lab fixtures (skill-resolve + detector + FP gate + evidence shape + bounded
  steps). 5 classes (xxe/idor/ssrf/sqli/xss). precision/recall 1.00, FP 0.00.
- +15 tests; `requirements.txt` (PyYAML); `evals/REPORT.md`.

### Phase 4 — learning-engine hardening
- Forward-only schema migrations (refuses downgrade, temp-DB tested).
- Dedupe by canonical signature; triage-driven bounded calibration; JSONL
  export/import (deterministic round-trip); backup/restore on schema mismatch.
- +22 tests. Invariants under test (score ∈ [0,1], unknown signals ignored, no
  session-level outcomes in `after_triage`).

### Phase 5 — operator tooling
- 5 offline CLIs on `operator_lib.py`: `response_diff`, `fp_hash`,
  `evidence_pack`, `scope_parse`, `report_render` (gated, never invents).
- +25 tests.

### Phase 6 — CI, quality, parity
- Consolidated `ci.yml`: Ubuntu+Windows × py3.12/3.13 matrix (preflight, pytest,
  engine audit, offline smoke, eval), registry-drift gate, coverage artifact,
  advisory ruff/mypy. LF normalization for Windows parity.
- `docs/OPERATIONS.md` + `docs/TROUBLESHOOTING.md`.

### Phase 7 — documentation & UX
- `README.md` (what it is/isn't, quickstart, ASCII architecture, safety model,
  eval results, known limitations); `docs/ARCHITECTURE.md`, `docs/COMMANDS.md`,
  `docs/ADDING_SKILLS.md`, this changelog, and `docs/RISK_REGISTER.md`.

## Integrations

### HexStrike AI MCP
- `opencode.json` → `mcp.servers.hexstrike`: a local MCP server that launches
  the upstream `hexstrike_mcp.py` stdio bridge against a locally-run
  `hexstrike_server.py` on `127.0.0.1:8888`. Reachable only while that server
  process is running; turn it off with `"disabled": true` or by removing it.
- `docs/HEXSTRIKE_MCP.md`: bilingual (AR/EN) install + run + verify guide for
  Windows and WSL/Linux, with the authorization/scope-lock doctrine restated.
- `AGENTS.md` §9: external MCP tool servers remain bound by Scope Lock (§3) —
  authorized in-scope targets only.
