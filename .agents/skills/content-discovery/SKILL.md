---
id: content-discovery
name: Content Discovery
phase: recon
severity: info
aliases: [content-discovery, dir-brute, path-discovery, forced-browsing]
tags: [discovery, recon, fuzzing, paths, hidden-endpoints]
---

# Content Discovery

## When to use / when not to
Use to find unlinked paths, files, and endpoints: admin panels, backups, `.env`/config,
`/actuator`, `/swagger`, `/graphql`, `*.md` docs, old versions, debug routes. **Do not**
lead with giant generic wordlists — tech-aware paths first, then app-type patterns,
wordlists last (per AGENTS.md scope rules).

## Attack model
- **Asset:** hidden surface not linked from the UI.
- **Authority decision:** n/a — discovery feeding exploitation.
- **Attacker input:** path requests (GET, read-only) within exact-host scope.
- **Expected proof:** a reachable, interesting path handed to the matching skill.

## Quick checks (safe, read-only first)
1. `robots.txt`, `sitemap.xml`, `security.txt`, `/.well-known/`, JS-referenced paths.
2. Tech-aware probes first: `/actuator`, `/swagger(-ui)`, `/.env`, `/graphql`,
   `/llms.txt`, `/*.md`, `/api/docs`, framework defaults for the detected stack.
3. App-type patterns next (admin/debug/backup/upload/export) for the app's category.
4. Wordlists LAST, rate-limited; always honor scope boundaries (no `FUZZ.<root>`).

## Payload / variant families
| Family | Technique | Safe? |
|---|---|---|
| Passive sources | wayback/gau/katana/crt.sh, JS paths | Yes |
| Tech-aware paths | stack-specific endpoints first | Yes |
| App-type patterns | admin/backup/debug/export/upload | Yes |
| Extension sweep | `.bak`, `.old`, `.zip`, `.sql`, `.json`, `.md` | Yes (read-only) |
| Recursive on hits | discovered dir → one level deeper | Yes (bounded) |
| Wordlist brute | tech-aware list, rate-limited | Yes (last, in-scope) |

## Bypass ladder (one variable at a time)
1. Source: passive (wayback/JS) → tech-aware → app-type → wordlist.
2. Matcher: status + length + content-type + redirect target (avoid soft-404s).
3. Casing/encoding: case variants, trailing slash, `%2e`/`..;/` normalization.
4. Recurse only on real hits; stop when results converge to noise.

## Evidence to capture
- The discovered path, its status/length/content-type, and why it's interesting.
- The source (passive vs fuzz) and the skill it was handed to.

## False-positive traps
- Soft 404s returning 200 with a generic page — baseline the 404 fingerprint.
- Catch-all SPA routes returning index.html for everything.
- WAF block pages with 200 status.
- Vendor/static paths with no security relevance.

## Stop conditions
Bounded recon: once interesting paths are queued, hand off to exploitation. Respect
circuit breakers (5x 403/429 → backoff) and scope; wordlists stay last and rate-limited.

## Chain opportunities
Exposed `.env`/backup → secrets → API/DB access; `/actuator`/debug → info disclosure →
RCE; swagger/graphql → full API surface. Feeds [[dorking]], [[api-testing]],
[[parameter-discovery]], [[lfi]].

## References
- OWASP WSTG "Review Webserver Metafiles" / content enumeration (CC BY-SA).
- SecLists wordlists (MIT, keep notice); ProjectDiscovery tooling docs.
- MITRE CWE-538 / CWE-425 (Forced Browsing / file exposure).

## Related skills
- [[recon]]
- [[dorking]]
- [[parameter-discovery]]
