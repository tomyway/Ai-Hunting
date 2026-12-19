# Operations

Day-to-day operation of the hunting framework: boot, hunt, update the learning
corpus, back up and restore the memory DB, and respond to a leaked-secret
incident. Everything here is offline and authorized-targets-only.

## Boot (preflight gate)

Always boot through the preflight gate. It self-heals runtime dirs, loads the
skill registry, and migrates the learning DB (backing it up first on a schema
change).

```bash
python scripts/runtime_preflight.py          # verbose
python scripts/runtime_preflight.py --quiet   # CI / scripted
```

A clean boot prints `preflight OK - workspace is ready`. If it reports a problem,
see [TROUBLESHOOTING.md](TROUBLESHOOTING.md).

Before a hunt you also need, at the repo root:
- `login.md` — your **owned** inbox for OTP/verification (copy `login.md.example`,
  fill the password). It is gitignored; never commit it.
- `memory/CONTEXT_LEDGER.md` — scope locked to an **authorized** target.

## Hunt

Hunting runs inside opencode via the commands in `.opencode/commands/`:

| Command | Purpose |
|---|---|
| `/recon` | collection only (surface, fingerprint, routes) |
| `/understand` | read the app, map features |
| `/dorking` | external discovery |
| `/scan` | targeted checks |
| `/hunt` | orchestrated hunt (orchestrator does all exploitation/validation) |
| `/mindmap` | per-target variant ledger |
| `/report` | gated report draft (only on explicit request) |

Scope is enforced: only targets you are authorized for (a bug-bounty program or
your own lab). The orchestrator keeps scope-lock on and stays notes-first — no
PoCs, exploit scripts, or reports unless you explicitly ask.

### Classifying a target's scope

```bash
python scripts/scope_parse.py program-policy.yaml --format ledger
python scripts/scope_parse.py program-policy.yaml --decide shop.acme.com
```

## Update the learning corpus

The learning pipeline is idempotent; run the whole thing or a single step:

```bash
python scripts/update_steps.py all              # fetch → process → index → learn
FETCH_SAMPLE=1 python scripts/update_steps.py all --offline   # offline smoke
python scripts/update_steps.py learn            # just re-ingest into the DB
```

## Evidence & reporting (gated)

```bash
# Score a captured baseline vs attack pair (0-4), noise filtered:
python scripts/response_diff.py baseline.http attack.http

# Check a response against the false-positive DB (nonzero exit = known FP):
python scripts/fp_hash.py attack.http

# Bundle redacted evidence for a confirmed finding:
python scripts/evidence_pack.py --root example.com --sub www \
  --finding-id f-abc123 --baseline base.http --attack atk.http \
  --url https://example.com/y --impact "cross-user read"

# Render a GATED report draft (refuses unless confirmed + proof + impact):
python scripts/report_render.py finding.json
```

`report_render.py` never publishes and never invents evidence; a finding that
isn't `confirmed`/`validated`/`reportable` with proof and an impact statement is
refused (exit 4).

## Back up & restore the learning DB

The memory DB lives at `learning_engine/memory/learning.db` (gitignored, with
`.db-*` backups also ignored). Preflight auto-backs-up on a schema upgrade.

```python
from learning_engine import engine
from learning_engine.core.storage import Database

eng = engine.LearningEngine(); eng.init_db()

# Manual backup (online, consistent):
backup = eng.backup_db()        # -> learning_engine/memory/learning.db-bak-...

# Restore a backup over the live DB:
Database.restore(backup, eng.db_path)
```

Portable export/import (deterministic JSONL, round-trips exactly):

```python
dump = eng.export_jsonl()                 # str of JSONL
open("corpus.jsonl", "w").write(dump)
eng.import_jsonl(open("corpus.jsonl").read())   # idempotent
```

## Incident: leaked secret

If a secret (API key, cookie, token, password) is exposed — in a commit, an
evidence bundle, a log, or output:

1. **Rotate first.** Revoke/rotate the credential at its source immediately;
   assume it is compromised the moment it left the workspace.
2. **Stop the spread.** Do not push. If it is already committed, remove it from
   the working tree and scrub history before any push
   (`git rm --cached`, then a history rewrite on your branch only).
3. **Scrub artifacts.** Re-run evidence through redaction — `evidence_pack.py`
   redacts auth/cookie headers, bearer/JWT, query secrets and long hex blobs;
   re-pack any bundle that predates redaction.
4. **Check the DB.** Secrets must never be in `learning.db`. If one was ingested,
   delete the finding and re-export to confirm it's gone.
5. **Record it.** Note the exposure, rotation, and scrub in the session ledger.
   Never store the secret itself in memory or in tracked files.

See also [TROUBLESHOOTING.md](TROUBLESHOOTING.md) for failure-mode fixes.
