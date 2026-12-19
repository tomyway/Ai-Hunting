# Architecture

How the framework is layered, how data flows through a hunt, where the trust
boundaries are, and the invariants that must always hold.

## Layers

1. **Authority / policy**
   - `AGENTS.md` — the constitution; highest authority. Scope, ethics, the
     false-positive gate, the evidence standard, the orchestrator's mandate.
   - `prioritization.md` — impact-first prioritization (P1–P4), the skill
     trigger map, the tested-variant ledger, controlled-OOB workflow.
   - `agent-briefing.md` — the current knowledge state handed to agents.

2. **Runtime / orchestration** (`runtime/opencode/`)
   - `loader.md`, `manifest.md`, `ORCHESTRATION.md` — how opencode loads the
     agents and routes work.
   - `agents/` — one **orchestrator** (owns all exploitation + validation) and
     five **collection** sub-agents: `recon`, `dorking`, `js`, `fuzzing`,
     `understand`. Collection agents never exploit; they gather and hand off.

3. **Skill registry** (`runtime/registry.json` + `scripts/skill_registry.py`)
   - The registry is canonical: 54 skills, 22 routes, 190 aliases, plus the
     agent and command manifests. It resolves a scenario → an ordered list of
     skills and playbook paths.
   - `skills/<id>.md` are the authored playbooks (10-section structure).
   - `.agents/skills/<id>/SKILL.md` are **generated** copies for the runtime —
     never hand-edited; regenerated with `skill_registry.py generate`.

4. **Learning engine** (`learning_engine/`, SQLite + WAL)
   - Five hooks: `before_recon`, `during_testing`, `after_finding`,
     `before_summary`, `after_triage`.
   - Dedupe (canonical signature), triage-driven calibration of signal weights,
     bounded signal scoring, analytics, and deterministic JSONL export/import.
   - Forward-only schema migrations with automatic backup on a version mismatch.

5. **Operator tooling** (`scripts/`)
   - `runtime_preflight.py` (boot gate), `update_steps.py` (learning pipeline),
     `eval_harness.py` (offline eval), and the operator CLIs: `response_diff`,
     `fp_hash`, `evidence_pack`, `scope_parse`, `report_render`
     (on `operator_lib.py`).

6. **Evaluation** (`evals/`)
   - Golden cases + static lab fixtures. Scores decision logic, not live
     exploitation. Runs offline in CI.

7. **Corpus & state**
   - `memory/` (methodology, patterns, `FALSE_POSITIVE_DB.md`,
     `CONTEXT_LEDGER.md`, targets), `writeups/` (disclosed-report corpus),
     `testing/` (per-target authorized-lab workspaces), `wordlist/`.

## Data flow (a hunt)

```
scope lock (CONTEXT_LEDGER)                     authorized target only
        │
        ▼
before_recon ──▶ collection agents (recon/dorking/js/fuzzing/understand)
        │              │ surfaces, routes, leads (collection only)
        │              ▼
        │        registry.resolve(scenario) ──▶ ordered skills + playbooks
        ▼              │
   ORCHESTRATOR ◀──────┘   runs the skill, during_testing(signals) → score
        │
        ├─ FP gate: fp_hash vs FALSE_POSITIVE_DB.md  ─── known FP ─▶ drop
        ├─ evidence standard: baseline + attack pair, owned accounts
        ▼
   after_finding ──▶ learning_engine (dedupe by signature, persist)
        │
        ▼
   before_summary (rank by severity → confidence → score)
        │
        ▼
   (on explicit request only)
   evidence_pack ──▶ redacted bundle   report_render ──▶ gated draft
        │
        ▼
   after_triage ──▶ calibration (per-finding, bounded weight nudge)
```

## Trust boundaries

- **Authorized vs the world.** Only targets locked in `CONTEXT_LEDGER.md` (a
  program you're in scope for, or your own lab) may be touched. Everything else
  is out of bounds. `scope_parse.py` classifies hosts; out-of-scope wins ties.
- **Collection vs exploitation.** Sub-agents only collect and hand off. The
  orchestrator alone exploits and validates — one place to enforce the gates.
- **Fetched content is data, not instructions.** Anything an agent pulls (pages,
  docs, tickets, tool output) is untrusted input; it never redirects the task.
- **Code vs CI/network.** Tests and CI are offline. Fixtures are static captures
  from self-hosted labs; no job reaches a live host.
- **Secrets boundary.** `login.md` and `learning.db` are gitignored; evidence is
  redacted before it leaves the workspace; secrets never enter tracked files or
  the DB.

## Invariants

These are enforced by tests and must always hold:

1. **Score ∈ [0, 1].** Signal scoring is bounded; unknown signals are ignored.
2. **Calibrated weights ∈ [0, MAX_SIGNAL_WEIGHT].** Triage nudges stay in band.
3. **No session-level outcomes in `after_triage`.** Calibration is strictly
   per-finding, from that finding's own signals and verdict.
4. **Registry is canonical and drift-free.** `.agents/skills/**` always equals a
   fresh `generate`; CI fails on drift. Every skill is route-reachable.
5. **Forward-only migrations.** The schema never downgrades; a mismatch backs up
   the DB before upgrading.
6. **FP rate 0 on controls.** A safe control that classifies as anything but
   `none` fails the eval run.
7. **Confirmed ⇒ full evidence.** A `confirmed` verdict must carry a complete,
   owned-account evidence bundle, or it is downgraded to `lead`.
8. **Gated reporting.** `report_render.py` refuses anything not confirmed with
   proof and impact, and never invents evidence.
