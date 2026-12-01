---
id: crlf-injection
name: CRLF Injection
phase: exploit
severity: medium
aliases: [crlf-injection, crlf, response-splitting, http-response-splitting]
tags: [injection, crlf, headers, response-splitting, client-side]
---

# CRLF Injection

## When to use / when not to
Use when input is reflected into an HTTP response header or a log line: `Location`
redirects, `Set-Cookie`, custom `X-` headers, cache keys, and any value echoed into
headers. **Do not** use where the framework strips/encodes `\r\n` (most modern stacks
do) once that is proven, or where the value only lands in the body (that is XSS).

## Attack model
- **Asset:** response headers, caches, downstream parsers, the victim's session.
- **Authority decision:** does the app write raw user input into a header without
  neutralizing `CR` (`%0d`) / `LF` (`%0a`)?
- **Attacker input:** `%0d%0a` sequences plus injected header/body content.
- **Expected proof:** a new header or a split response demonstrably controlled by
  your input, server-side.

## Quick checks (safe, read-only first)
1. Baseline the reflecting endpoint (e.g. the `Location` of a redirect param).
2. Inject an encoded CRLF + a benign marker header:
   `%0d%0aX-CRLF-Test:MARKER123` and inspect raw response headers.
3. Try `%0d%0a` variants: `%0D%0A`, `\r\n`, `%E5%98%8A%E5%98%8D` (unicode CRLF).
4. Only confirm header injection — do not stage victim-facing cache attacks on prod.

## Payload / variant families
| Family | Example | Safe? |
|---|---|---|
| Header inject | `...%0d%0aX-CRLF-Test:MARKER123` | Yes (your own header) |
| Cookie inject | `%0d%0aSet-Cookie:crlftest=1` | Yes (sets a harmless cookie) |
| Encoding variants | `%0D%0A`, `%250d%250a`, unicode `%E5%98%8A` | Yes |
| Response splitting | inject full second response head+body | Caution (no prod cache poisoning) |
| Open-redirect combo | CRLF in `Location` to add headers | Yes (marker) |
| Log forging to deceive responders | — | **No** (integrity harm) |

## Bypass ladder (one variable at a time)
1. Encoding: `%0d%0a` → `%0D%0A` → double-encode `%250d%250a` → unicode CRLF.
2. Position: query param → path segment → fragment-of-header reflection point.
3. Header target: `Location` → `Set-Cookie` → custom reflected header.
4. Prefix trick: leading `%20`/`%09` or a bare `%0a` where `%0d` is filtered.
5. Transport: GET → POST body reflected into a header.

## Evidence to capture
- Baseline response headers vs injected response showing the attacker-controlled
  header (raw bytes, not a rendered view).
- The exact payload + reflection point; endpoint, method, account context.
- If it enables a chain (XSS/cache), capture that proof separately.

## False-positive traps
- A proxy/browser normalizing the view — always read raw bytes.
- The marker appearing in the body, not a header (that is reflected XSS, not CRLF).
- Framework returning the literal `%0d%0a` un-decoded (no injection).
- WAF reflecting the payload in its own block page.

## Stop conditions
Stop once one attacker-controlled header is proven. Do not poison shared/production
caches, forge misleading log entries, or target real users. Exhaust encoding +
position + target families before marking safe.

## Chain opportunities
CRLF → `Set-Cookie` (session fixation), → reflected XSS via injected body, → cache
poisoning, → header-based auth confusion. See [[open-redirect]], [[xss]],
[[cache-poisoning]], [[host-header-injection]].

## References
- OWASP WSTG "Testing for HTTP Splitting/Smuggling"; OWASP CRLF guidance (CC BY-SA).
- PortSwigger Web Security Academy — HTTP response header injection (summary + link only).
- MITRE CWE-93 (Improper Neutralization of CRLF Sequences).
- PayloadsAllTheThings — CRLF Injection (MIT, keep notice).

## Related skills
- [[open-redirect]]
- [[xss]]
- [[http-request-smuggling]]
