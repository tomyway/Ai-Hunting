# Ai-Hunting

An evidence-driven, authorized-only bug-bounty hunting framework that runs
inside [opencode](https://opencode.ai). One orchestrator does all exploitation
and validation; five collection sub-agents feed it recon. Every promotion from
observation to reportable finding is gated by a false-positive filter, an
evidence standard, and impact-based prioritization — measured by an offline
evaluation harness.

## What it is

- A **decision system** for hunting: skill routing, a false-positive gate, an
  evidence standard, and impact-first prioritization (P1–P4).
- **Notes-first.** It records observations and leads; it writes PoCs, evidence
  bundles, and reports only when you explicitly ask.
- **Measured.** An offline eval harness scores the decision logic (precision,
  recall, false-positive rate, coverage) so "it works" is a number, not a claim.
- **Authorized-targets-only**, offline in CI, with scope locking on by default.

## What it is NOT

- Not an autonomous exploit cannon. It will not test live third-party targets,
  and it does not auto-submit reports.
- Not a scanner. It reasons about a target and routes skills; it does not fire a
  fixed payload list at everything.
- Not a guarantee. Skill coverage is partial and growing; see
  [Known limitations](#known-limitations).

## 5-minute quickstart

```bash
# 1. Install deps (Python 3.12+; Kali recommended for the recon toolchain).
pip install -r requirements.txt pytest
#    Full host bootstrap (Kali/WSL or VPS): see SETUP.md / setup.sh / setup.ps1

# 2. Boot gate — self-heals runtime dirs, loads the registry, migrates the DB.
python scripts/runtime_preflight.py

# 3. Prove the decision logic is healthy (offline, no traffic).
python scripts/skill_registry.py check      # 54 skills / 22 routes / 190 aliases
python scripts/eval_harness.py run           # precision/recall 1.00, FP 0.00
python -m pytest scripts/ -q                 # full suite

# 4. Before a hunt, at the repo root:
cp login.md.example login.md                 # owned inbox for OTP (gitignored)
#    and lock scope to an AUTHORIZED target in memory/CONTEXT_LEDGER.md
```

Then drive a hunt from opencode with the commands in `.opencode/commands/`
(see [docs/COMMANDS.md](docs/COMMANDS.md)). Day-to-day operation, backup/restore,
and the leaked-secret runbook are in [docs/OPERATIONS.md](docs/OPERATIONS.md).

## Architecture (at a glance)

```
                         ┌─────────────────────────────┐
   Authority (rules)     │  AGENTS.md  ·  prioritization │
                         │  (constitution + P1–P4)      │
                         └───────────────┬──────────────┘
                                         │ governs
        ┌────────────────────────────────▼─────────────────────────────┐
        │                      ORCHESTRATOR                              │
        │   owns ALL exploitation + validation · scope-lock · FP gate   │
        └───┬───────────────┬───────────────┬───────────────┬──────────┘
            │ spawns (collection only, ≤3 concurrent)        │ uses
    ┌───────▼──┐ ┌──────────▼─┐ ┌──────▼────┐ ┌────▼─────┐   │
    │ recon    │ │ dorking    │ │ js        │ │ fuzzing  │   │   understand
    └──────────┘ └────────────┘ └───────────┘ └──────────┘   │
                                                              ▼
        ┌──────────────┐   routes    ┌───────────────────────────────┐
        │ registry.json │────────────▶│  skills/<id>.md  (54 playbooks)│
        └──────────────┘             │  → .agents/skills/<id>/SKILL.md │
                                     └───────────────────────────────┘
            │ findings / triage                     ▲ recall / score
            ▼                                        │
   ┌───────────────────────┐   evaluated by   ┌──────┴───────────────┐
   │ learning_engine (SQLite)│◀──────────────▶│ evals/ (offline eval) │
   │ dedupe · calibration    │                │ precision/recall/FP   │
   └───────────────────────┘                  └──────────────────────┘
```

Full detail: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Safety model

- **Authorized only.** Targets must be a program you're in scope for or your own
  lab. Scope is locked in `memory/CONTEXT_LEDGER.md`; the orchestrator refuses
  out-of-scope surfaces.
- **No live third-party traffic in tests/CI.** Eval fixtures are static captures
  from self-hosted OSS labs (Juice Shop / WebGoat / DVWA / crAPI / VAmPI).
- **Notes-first & gated output.** PoCs, evidence bundles, and reports are
  produced only on explicit request; `report_render.py` refuses anything not
  `confirmed`/`validated`/`reportable` with proof and impact, and never invents
  evidence.
- **Secrets stay out.** `login.md` and the learning DB are gitignored; evidence
  is redacted (`evidence_pack.py`); a leaked-secret runbook is in OPERATIONS.md.
- **Prompt-injection hygiene.** Content the agents fetch is data, not
  instructions.

## Evaluation results

Offline decision-logic eval (`python scripts/eval_harness.py run`):

| Metric | Value |
|---|---|
| Precision | 1.00 |
| Recall | 1.00 |
| False-positive rate (controls) | 0.00 |
| Skill coverage | 5 / 54 classes (MVP) |
| Full test suite | 160 passing |

Per-case detail: [evals/REPORT.md](evals/REPORT.md). Metrics history:
[docs/CHANGELOG.md](docs/CHANGELOG.md).

## Known limitations

- **No auto-reporting.** Reports are drafts, gated, and only on request. A human
  reviews and submits.
- **No live-target testing by the framework's automation.** Validation against a
  lab is a separate, explicitly-invoked step; CI never touches a host.
- **Coverage is partial.** The eval harness covers 5 of 54 skill classes; a
  skill without a fixture is listed under "known gaps," not silently trusted.
- **Decision logic ≠ exploit engine.** The harness scores routing/FP/evidence
  shape, not end-to-end exploitation.
- **Lint/type debt is tracked, not clean.** `ruff`/`mypy --strict` run advisory
  in CI; they surface debt without blocking.

## Documentation

| Doc | What's in it |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | layers, data flow, trust boundaries, invariants |
| [docs/COMMANDS.md](docs/COMMANDS.md) | `/hunt` `/scan` `/recon` `/dorking` `/understand` `/update` `/report` `/mindmap` |
| [docs/ADDING_SKILLS.md](docs/ADDING_SKILLS.md) | how to author a skill playbook |
| [docs/OPERATIONS.md](docs/OPERATIONS.md) | boot, hunt, update, backup/restore, incident runbook |
| [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) | common failures and fixes |
| [docs/HEXSTRIKE_MCP.md](docs/HEXSTRIKE_MCP.md) | wire the HexStrike AI MCP server into opencode (opt-in) |
| [docs/CHANGELOG.md](docs/CHANGELOG.md) | before/after metrics per phase |
| [docs/RISK_REGISTER.md](docs/RISK_REGISTER.md) | residual risks + mitigations |
| [SETUP.md](SETUP.md) | host bootstrap (Kali/WSL, VPS) |
| [AGENTS.md](AGENTS.md) | the constitution (highest authority) |
