---
id: cache-poisoning
name: Web Cache Poisoning
phase: exploit
severity: high
aliases: [cache-poisoning, web-cache-poisoning, cache-deception]
tags: [infrastructure, cache, headers, edge, server-side]
---

# Web Cache Poisoning / Deception

## When to use / when not to
Use behind a cache/CDN (Cloudflare, Akamai, Varnish, Fastly) where responses are
shared across users: cached HTML, JS, or API responses, and URL patterns that may be
cached by extension. Covers both **poisoning** (store a harmful response) and
**deception** (trick the cache into storing a victim's private response). **Do not**
run poisoning that would harm real users on production — prove it with an unkeyed
input and your own cache-buster.

## Attack model
- **Asset:** the shared cache (all users of a cached URL) or a victim's cached private page.
- **Authority decision:** does an unkeyed input (header/param the cache ignores in its
  key) influence the cached response; or does the cache store authenticated pages?
- **Attacker input:** unkeyed headers (`X-Forwarded-Host`, `X-Forwarded-Scheme`,
  `X-Host`, custom), or a crafted path/extension.
- **Expected proof:** your injected content served from cache to a separate request —
  demonstrated on a unique, self-chosen cache key you control (not a live shared URL).

## Quick checks (safe, read-only first)
1. Identify caching: `X-Cache`, `Age`, `CF-Cache-Status`, `Cache-Control` headers.
2. Add a cache-buster param (`?cb=UNIQUE`) so your tests key separately from real traffic.
3. Probe unkeyed headers reflected into the response (`X-Forwarded-Host` → links/scripts).
4. Deception: request `/account?x=.css` style and see if a private page gets cached.

## Payload / variant families
| Family | Example (always with your own `?cb=UNIQUE`) | Safe? |
|---|---|---|
| Unkeyed host header | `X-Forwarded-Host: evil.example` reflected in a link | Yes (own key) |
| Unkeyed scheme/port | `X-Forwarded-Scheme: nothttps` → redirect loop/link | Yes |
| Param cloaking | duplicate/encoded params the cache keys differently | Yes |
| Cache deception | `/profile/foo.css` caches an authenticated page | Caution (own acct) |
| Fat GET / method quirks | body on GET changing response but not key | Yes |
| Poisoning a live shared URL on prod | — | **No** (user harm) |

## Bypass ladder (one variable at a time)
1. Unkeyed input: host → scheme → port → custom header → cookie → param.
2. Reflection target: link `href`/`src` → redirect `Location` → inline script value.
3. Keying: find an input that affects the body but not the cache key.
4. Deception path: extension trick → path delimiter → normalization gap.

## Evidence to capture
- The request with the unkeyed input + `cb` buster, then a **second** clean request to
  the same key showing the cached injected content (with `X-Cache: HIT`/`Age`).
- For deception: a cached private page fetched without the victim's session (own acct).
- Cache layer identification; impact (stored XSS/redirect/private-data exposure).

## False-positive traps
- Reflection that is **not** cached (keyed input, or `Cache-Control: private`).
- `X-Cache: MISS` on the confirmation request (never actually cached).
- Your own cache-buster making it look stored when it is per-request.
- A reflected header that is HTML-encoded (no script/redirect impact).

## Stop conditions
Stop once injected content is served from cache on a key you control, or a private page
is shown cached (own account). Never poison live shared URLs real users hit. Exhaust
unkeyed-input + reflection-target families before marking safe.

## Chain opportunities
Cache poisoning → stored XSS to all users of a URL; → redirect to attacker; → cache
deception exposing other users' private data. See [[xss]], [[host-header-injection]],
[[open-redirect]], [[crlf-injection]].

## References
- PortSwigger Web Security Academy — Web cache poisoning / deception (summary + link only).
- OWASP WSTG caching / HTTP header guidance (CC BY-SA).
- MITRE CWE-525 / CWE-444-adjacent caching weaknesses.

## Related skills
- [[host-header-injection]]
- [[xss]]
- [[open-redirect]]
