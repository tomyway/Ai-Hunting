# Command reference

Commands live in `.opencode/commands/` and run inside opencode. Each takes a
target or free-form notes as `$ARGUMENTS` and operates under the rules in
`AGENTS.md` and `prioritization.md`. All are **authorized-targets-only** and
scope-locked; collection commands are passive/read-first, and exploitation is
the orchestrator's job.

| Command | Phase | Input | Output |
|---|---|---|---|
| `/recon` | discovery | target / notes | prioritized attack surface, routes, ranked leads (collection only) |
| `/understand` | discovery | target / notes | behavioral map of the app's features — no payloads, read & record |
| `/dorking` | discovery | target / notes | OSINT: exposed assets, docs, leaked info (passive) |
| `/scan` | triage | scans / leads | conservative exploit-first triage of existing scans and leads |
| `/hunt` | exploit | target / notes | full orchestrated hunt; orchestrator does all exploitation + validation |
| `/mindmap` | analysis | target | knowledge-graph JSON of assets/findings from the learning engine |
| `/update` | learning | — | runs the intel pipeline: fetch → process → index → learn → briefing |
| `/report` | output (gated) | confirmed finding(s) | a triager-ready report draft — confirmed, evidence-backed only |

## Details

### `/recon` — discovery
Exploit-first, scope-safe discovery. Recon is a **bounded input**, never the goal.
Produces the attack surface and ranked handoff leads; it does not exploit.

### `/understand` — behavioral mapping
Reads the application and records how its features work before any testing. No
payloads are sent.

### `/dorking` — OSINT
Purely passive search-engine reconnaissance for exposed assets, documents, and
leaked information.

### `/scan` — triage
Conservative, exploit-first triage of existing scans and leads against an
authorized target. Promotes only what passes the FP gate and evidence standard.

### `/hunt` — orchestrated hunt
The main loop. The orchestrator spawns the collection sub-agents (≤3 concurrent),
resolves skills via the registry, and performs all exploitation and validation
itself behind the FP gate and evidence standard. Step 0 is conditional: with
`login.md` configured it can exercise auth-dependent surfaces; unconfigured, it
defers those instead of hard-blocking.

### `/mindmap` — graph
Emits a knowledge-graph JSON (assets, findings, relationships) built from the
learning engine. Pairs with `prioritization.md`'s tested-variant ledger.

### `/update` — learning pipeline
Runs `fetch → process → index → learn → briefing` over the write-up corpus. The
same pipeline is scriptable and offline-testable:

```bash
python scripts/update_steps.py all                 # full pipeline
FETCH_SAMPLE=1 python scripts/update_steps.py all --offline   # offline smoke
```

### `/report` — gated output
Renders a triager-ready report from **confirmed, evidence-backed** findings only.
Never auto-submits. The scriptable equivalent, `scripts/report_render.py`,
refuses anything not `confirmed`/`validated`/`reportable` with proof and impact
(exit 4) and never invents evidence.

## Operator CLIs (outside opencode)

These back the commands and are directly runnable; see
[OPERATIONS.md](OPERATIONS.md):

- `response_diff.py` — score a baseline vs attack pair (0–4), noise-filtered.
- `fp_hash.py` — FP signature + `FALSE_POSITIVE_DB.md` lookup.
- `evidence_pack.py` — redacted evidence bundle.
- `scope_parse.py` — program policy → scope-ledger rows / host classification.
- `report_render.py` — gated report draft.
