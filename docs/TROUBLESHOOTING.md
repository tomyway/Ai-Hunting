# Troubleshooting

Common failures and their fixes. Everything is offline and local; none of these
steps send traffic anywhere.

## Preflight fails

Run `python scripts/runtime_preflight.py` (verbose) and match the message:

| Message | Cause | Fix |
|---|---|---|
| `missing command: .opencode/commands/<x>.md` | a command file was removed | restore it; commands are part of the contract |
| `registry: ...` | registry inconsistency | `python scripts/skill_registry.py check` for detail |
| `learning engine failed to initialize: ...` | DB locked or corrupt | close other processes; if corrupt, restore a backup (below) |
| missing `logs/sessions` or `logs/runs` | fresh clone | preflight self-heals these via `ensure_runtime_dirs()`; just re-run |

## Registry / `.agents` drift (CI fails on `git diff --exit-code .agents/`)

The generated runtime copies are out of sync with `skills/`.

```bash
python scripts/skill_registry.py generate
git add .agents/ && git commit -m "chore: regenerate runtime skills"
```

Never hand-edit `.agents/skills/**`; edit `skills/<id>.md` and the registry, then
regenerate. The generator writes LF line endings so the drift check is stable on
Windows too (backed by `.gitattributes`).

## Registry check reports an alias collision or unknown route

- **alias collision** — two skills claim the same alias. Rename one alias in the
  skill frontmatter *and* `runtime/registry.json`, then regenerate.
- **route references unknown skill** — a route in `registry.json` names a skill
  id that doesn't exist. Fix the id (it must match a `skills/<id>.md`).
- Validate ids with `python scripts/skill_registry.py resolve <name>`.

## Learning-engine schema mismatch

On a schema change, preflight backs up the DB (`learning.db-bak-<version>-...`)
and migrates forward automatically. Migrations are **forward-only**:

- `DB schema X is newer than code Y; refusing to downgrade` — your checkout is
  older than the DB. Update the code, or restore a backup from before the newer
  DB was created. Do not force a downgrade.

## Restore the learning DB from a backup

```python
from learning_engine import engine
from learning_engine.core.storage import Database
eng = engine.LearningEngine()
Database.restore("learning_engine/memory/learning.db-bak-1.0.0-<stamp>", eng.db_path)
```

Backups and the live DB are gitignored; if a backup is missing, rebuild the
corpus with `python scripts/update_steps.py all`.

## Tests fail on `testing/` fixture churn

Some engine tests rewrite `testing/.../bootstrap.md`. That is expected churn, not
a failure. Revert before committing:

```bash
git checkout -- testing/
```

## Eval harness errors

- `eval_harness requires PyYAML` — `pip install -r requirements.txt`.
- `missing fixture file: ...` — a case references a fixture that isn't on disk;
  check `evals/fixtures/<name>/` has `request.http`, `response.http`,
  `signal.json` (and `baseline.http` for confirmed cases).
- A control reported as a false positive fails the run — the detector's
  `confirmed_when` marker is also present in the safe control; tighten the proof
  marker so only the vulnerable fixture produces it.

## `fp_hash.py` always says `known_fp: false`

The signature isn't in `memory/FALSE_POSITIVE_DB.md`, or you pointed `--fp-db`
at the wrong file. The hash is `SHA256(status:body-length:body-substring)[:8]`
over the **noise-normalized** body — a different status or body length yields a
different hash by design.

## Windows: line-ending or path problems

`.gitattributes` forces LF on all text files. If you see spurious diffs after a
checkout, run `git add --renormalize .`. All tooling uses `pathlib`, so paths are
cross-platform; use forward slashes in config and policy files.

## Something touched the network / a live host

Stop. This framework is authorized-targets-only and offline in CI. Fixtures and
tests must never reach a real host. If a run attempted outbound traffic, check
the target in `memory/CONTEXT_LEDGER.md` is one you are authorized for and that
you didn't point a tool at a third-party lab. See the incident steps in
[OPERATIONS.md](OPERATIONS.md).
