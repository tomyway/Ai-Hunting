---
id: parameter-discovery
name: Parameter Discovery
phase: exploit
severity: low
aliases: [parameter-discovery, param-mining, parameter-analysis-and-guessing, param-discovery]
tags: [discovery, parameters, fuzzing, api, hidden-params]
---

# Parameter Discovery

## When to use / when not to
Use to uncover hidden/undocumented parameters that unlock debug modes, authz bypasses,
mass-assignment fields, or alternate code paths. Run on endpoints that look like they
"do more" than their visible inputs. **Do not** blast huge wordlists blindly — mine
first (JS, docs, similar endpoints), then fuzz with tech-aware lists.

## Attack model
- **Asset:** hidden parameters that change behavior (`debug`, `admin`, `role`,
  `preview`, `format`, `callback`, internal flags).
- **Authority decision:** n/a — discovery that feeds exploitation.
- **Attacker input:** candidate parameters added to requests (read-only probes first).
- **Expected proof:** a parameter that measurably changes the response/behavior,
  handed to the matching skill.

## Quick checks (safe, read-only first)
1. Mine candidates from JS ([[js-deep-analysis]]), API docs, sibling endpoints, and
   response bodies (echoed field names).
2. Reflected-param probe: add `?paramname=MARKER` and diff the response.
3. Try high-signal names: `debug`, `test`, `admin`, `role`, `id`, `user`, `format`,
   `callback`, `redirect`, `next`, `preview`, `internal`.
4. Use a param-mining tool (e.g. Arjun/`x8`) with conservative rate limits when manual
   mining is exhausted.

## Payload / variant families
| Family | Technique | Safe? |
|---|---|---|
| Mined names | from JS/docs/siblings | Yes |
| Reflection diff | `?p=MARKER` body/header diff | Yes |
| Behavior flags | `debug=1`, `admin=true`, `test=1` | Yes (read-only) |
| Method/location | query vs body vs header vs JSON key | Yes |
| Wordlist fuzz | tech-aware param list, rate-limited | Yes (bounded) |
| Mass-assignment feed | discovered write fields | Yes (hand to [[mass-assignment]]) |

## Bypass ladder (one variable at a time)
1. Source: mined names → common high-signal → wordlist (last).
2. Location: query string → POST body → JSON key → header → cookie.
3. Value: boolean → numeric → id → url → role string.
4. Handoff: behavior-changing param → the skill that exploits it.

## Evidence to capture
- The endpoint, the discovered parameter, and the baseline-vs-with-param response diff
  proving a behavior change.
- Where the candidate came from (JS/docs/fuzz); the skill it was handed to.

## False-positive traps
- Params echoed in the body with no behavior change (reflection ≠ effect).
- Cache/CSRF noise causing diffs unrelated to the param.
- A param the app accepts but ignores.
- Rate-limit/WAF responses mistaken for a new code path.

## Stop conditions
Bounded discovery: once behavior-changing params are found and queued, hand off. Keep
wordlist fuzzing rate-limited and in-scope; stop when diffs converge to noise.

## Chain opportunities
Hidden `debug/admin` param → info disclosure / authz bypass; discovered write field →
mass assignment; `callback/redirect` → SSRF/open-redirect. Feeds [[mass-assignment]],
[[business-logic]], [[ssrf]], [[open-redirect]].

## References
- OWASP WSTG "Testing for Hidden Parameters" / information gathering (CC BY-SA).
- PortSwigger Web Security Academy — finding hidden parameters (summary + link only).
- MITRE CWE-233 / CWE-472 (parameter handling weaknesses).

## Related skills
- [[js-deep-analysis]]
- [[mass-assignment]]
- [[content-discovery]]
