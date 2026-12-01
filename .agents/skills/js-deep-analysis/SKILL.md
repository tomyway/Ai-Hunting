---
id: js-deep-analysis
name: JS Deep Analysis
phase: exploit
severity: medium
aliases: [js-deep-analysis, js-analysis, javascript-analysis, source-map-analysis]
tags: [discovery, javascript, source-maps, endpoints, secrets]
---

# JS Deep Analysis

## When to use / when not to
Use on every discovered JS bundle, chunk, and source map — the richest source of hidden
endpoints, secrets, feature flags, and client-side logic. Run it immediately on any JS
touching the active flow, auth/API bundles first. **Do not** treat extraction as the
finding: every endpoint/secret found must be handed to the matching skill and tested.

## Attack model
- **Asset:** hidden attack surface (undocumented APIs, GraphQL ops, routes, keys).
- **Authority decision:** n/a — this is discovery that feeds exploitation.
- **Attacker input:** fetching and parsing JS/source maps (read-only).
- **Expected proof:** n/a directly; output is a prioritized target list with attack
  models for the orchestrator.

## Quick checks (safe, read-only first)
1. Inventory all `<script>`/dynamic imports; fetch each bundle (auth-aware if gated).
2. Try source maps: `<file>.js.map`, `//# sourceMappingURL`, and common path guesses.
3. Extract: endpoints/paths, API bases, GraphQL queries/mutations, OAuth client ids,
   internal URLs, feature flags, role checks, secrets/token prefixes, S3/cloud refs.
4. Diff pre-auth vs post-auth bundles for gated routes/capabilities.

## Payload / variant families
| Family | What to pull | Safe? |
|---|---|---|
| Endpoint mining | fetch/XHR/axios URLs, path templates | Yes (read-only) |
| GraphQL ops | queries/mutations/subscriptions, schema hints | Yes |
| Secret scan | API keys, tokens, client ids, signing hints | Yes (prefix only) |
| Source maps | reconstruct original source + comments | Yes |
| Route/flag discovery | framework routes, feature flags, role gates | Yes |
| Client logic | validation, signing, state machines to abuse | Yes |

## Bypass ladder (one variable at a time)
1. Access: public bundles → authenticated bundles → lazy/async chunks.
2. Source maps: direct `.map` → header hint → path permutations → inline base64.
3. Extraction depth: strings → AST/regex for endpoints → reconstructed logic.
4. Handoff: each find → resolver (`skill_registry.py resolve`) → test with that skill.

## Evidence to capture
- The bundle/source-map URL, the extracted item (endpoint/secret-prefix/route), and
  where it was found (file:line in reconstructed source).
- A prioritized target list with a one-line attack model per item.

## False-positive traps
- "Secrets" that are public client ids / publishable keys (not sensitive).
- Dead/legacy endpoints that 404 (verify before prioritizing).
- Vendored third-party code mistaken for the app's own surface.
- Minified noise read as identifiers — confirm against real requests.

## Stop conditions
This is bounded discovery: once the active flow's bundles are mined and targets queued,
hand off to exploitation. Do not keep collecting without testing (exploit-first).

## Chain opportunities
JS discovery → undocumented mutation → IDOR/privesc; source map → secret → API access;
hidden admin route → BFLA. Feeds [[api-testing]], [[graphql]], [[idor]], [[bfla]],
[[parameter-discovery]].

## References
- OWASP WSTG information-gathering / client-side review (CC BY-SA).
- PortSwigger Web Security Academy — information disclosure / JS (summary + link only).
- MITRE CWE-200 (Exposure of Sensitive Information).

## Related skills
- [[parameter-discovery]]
- [[api-testing]]
- [[graphql]]
