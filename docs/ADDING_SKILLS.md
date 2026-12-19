# Adding a skill

A skill is a playbook for one vulnerability class or technique. This is the
canonical guide. The registry is the source of truth; the runtime copies under
`.agents/skills/` are generated and must never be hand-edited.

## 1. Write the playbook — `skills/<id>.md`

Use a short, kebab-case `<id>` (e.g. `xxe`, `request-smuggling`). Frontmatter:

```yaml
---
id: xxe
name: XML External Entity
phase: exploit            # recon | exploit
severity: high            # info | low | medium | high
aliases: [xxe, xml-external-entity, xxe-injection]
tags: [injection, parser, xml, file-read, server-side, oob]
---
```

Then the **10-section body** (keep every heading, in this order):

| Section | What goes in it |
|---|---|
| `## When to use / when not to` | the surface that triggers it; when it does **not** apply |
| `## Attack model` | asset, authority decision, attacker input, expected proof |
| `## Quick checks (safe, read-only first)` | the first, non-destructive probes |
| `## Payload / variant families` | a table with a **Safe?** column |
| `## Bypass ladder (one variable at a time)` | ordered escalation, one change per step |
| `## Evidence to capture` | the request/response pair + effect that proves it |
| `## False-positive traps` | what looks like the bug but isn't |
| `## Stop conditions` | when to stop (one proven effect, owned accounts) |
| `## Chain opportunities` | what this feeds into (`[[other-skill]]` links) |
| `## References` | OWASP/CWE/CAPEC — paraphrased and cited, never pasted verbatim |
| `## Related skills` | `[[wiki-links]]` to siblings |

Rules of the house: **safe, read-only first**; owned accounts only; mark unsafe
variants clearly; paraphrase and cite sources (no verbatim copyrighted text); no
severity inflation.

## 2. Register it — `runtime/registry.json`

The registry is hand-maintained and canonical. Add three things:

```jsonc
// skills: id -> metadata (must mirror the frontmatter; file points at the source)
"xxe": {
  "name": "XML External Entity",
  "phase": "exploit",
  "severity": "high",
  "aliases": ["xxe", "xml-external-entity", "xxe-injection"],
  "tags": ["injection", "parser", "xml", "file-read", "server-side", "oob"],
  "file": "skills/xxe.md"
},
```

- **aliases map** — add every alias as a flat entry `"<alias>": "<id>"`. Each
  alias must be unique across all skills (a collision fails `check`).
- **routes** — add the `<id>` to at least one route (e.g. `parser`, `injection`)
  and to the `full` route. Every skill must be reachable by a route, and `full`
  must contain all skills, or the tests fail.

## 3. Generate the runtime copy

```bash
python scripts/skill_registry.py generate      # writes .agents/skills/<id>/SKILL.md (LF)
```

Never edit `.agents/skills/**` by hand — the next `generate` overwrites it, and
CI fails on drift.

## 4. Verify

```bash
python scripts/skill_registry.py check         # must be clean
python scripts/skill_registry.py resolve xxe   # id + each alias should resolve
python -m pytest scripts/test_skill_registry.py scripts/test_doc_consistency.py -q
python scripts/runtime_preflight.py --quiet
```

`check` enforces: source file exists, frontmatter fields present, every alias
maps both ways, routes reference known skills, and the runtime copy is in sync.
The test suite also enforces the skill-count ceiling (currently 60) and that
every skill is route-reachable.

## 5. (Optional) Add an eval fixture

To put the skill under measurement, add a vulnerable fixture + a safe control
and a golden case — see [../evals/README.md](../evals/README.md). A skill with no
fixture is listed under "known gaps" in `evals/REPORT.md`, not silently trusted.

## Checklist

- [ ] `skills/<id>.md` with frontmatter + all 10 sections, safe-first, cited
- [ ] registry: `skills` entry, `aliases` entries (unique), in ≥1 route + `full`
- [ ] `generate` run; `.agents/skills/<id>/SKILL.md` present, no drift
- [ ] `check` clean, `resolve` works, tests + preflight green
- [ ] (optional) eval fixture + golden case
