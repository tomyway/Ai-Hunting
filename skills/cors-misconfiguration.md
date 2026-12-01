---
id: cors-misconfiguration
name: CORS Misconfiguration
phase: exploit
severity: high
aliases: [cors-misconfiguration, cors, cors-misconfig]
tags: [client-side, cors, headers, api, cross-origin]
---

# CORS Misconfiguration

## When to use / when not to
Use on any authenticated API that returns `Access-Control-Allow-Origin` (ACAO),
especially JSON endpoints returning user/tenant data with cookies or tokens. **Do
not** treat a wildcard `ACAO: *` **without** `Allow-Credentials: true` on public,
non-sensitive data as a finding.

## Attack model
- **Asset:** authenticated responses readable cross-origin (session data, PII, tokens).
- **Authority decision:** does the server reflect/trust an attacker origin AND allow
  credentials, letting `evil.com` read the victim's authenticated response?
- **Attacker input:** the `Origin` request header.
- **Expected proof:** a cross-origin read of another user's authenticated data,
  demonstrated with ACAO reflecting your origin + `Allow-Credentials: true`.

## Quick checks (safe, read-only first)
1. Send the authenticated request with `Origin: https://evil.example` and read the
   response ACAO/`Allow-Credentials` headers.
2. Test reflection: does ACAO echo your arbitrary origin?
3. Test `null`: `Origin: null` (sandboxed iframe/data-URI trust).
4. Test subdomain/suffix trust: `Origin: https://target.evil.example`, `https://evil-target.com`.

## Payload / variant families
| Family | `Origin` sent | Safe? |
|---|---|---|
| Reflected origin | `https://evil.example` | Yes (read own session) |
| Null origin | `null` | Yes |
| Suffix/prefix match | `https://target.com.evil.example` | Yes |
| Subdomain trust | `https://sub.target.com` (if attacker-controllable) | Caution |
| Pre-domain / regex gap | `https://eviltarget.com`, `https://target.com.evil` | Yes |
| Exfil of third-party data | reading a real victim's data | **No** (use your own 2 accounts) |

## Bypass ladder (one variable at a time)
1. Origin value: exact → reflected arbitrary → `null` → subdomain → suffix/prefix gap.
2. Credentials: confirm `Allow-Credentials: true` (without it, no cookie-based read).
3. Method/preflight: simple request → forced preflight (`OPTIONS`) handling gaps.
4. Scheme/port: `http` vs `https`, non-standard ports in the trusted-origin regex.

## Evidence to capture
- The request with your `Origin` and the response headers (ACAO echo + Allow-Credentials).
- A minimal PoC concept (an HTML page that would read the response) — do **not** run it
  against a real victim; prove with your own two accounts.
- Endpoint, data sensitivity, account/tenant context.

## False-positive traps
- `ACAO: *` with no credentials on public data (not exploitable for private data).
- Reflection without `Allow-Credentials` and no bearer-in-JS (can't read with cookies).
- CORS on an endpoint that returns nothing sensitive.
- A CDN echoing Origin on static assets.

## Stop conditions
Stop once a credentialed cross-origin read of sensitive data is shown (your own
accounts). Do not harvest third-party data. Exhaust origin-value + credentials families
before concluding safe.

## Chain opportunities
CORS → cross-origin theft of CSRF tokens / API keys → CSRF or ATO; → tenant data read.
See [[csrf]], [[idor]], [[account-takeover-chains]], [[postmessage-security]].

## References
- OWASP WSTG "Testing Cross Origin Resource Sharing"; OWASP CORS guidance (CC BY-SA).
- PortSwigger Web Security Academy — CORS (summary + link only).
- MITRE CWE-942 (Permissive Cross-domain Policy with Untrusted Domains).

## Related skills
- [[csrf]]
- [[idor]]
- [[postmessage-security]]
