---
id: host-header-injection
name: Host Header Injection
phase: exploit
severity: high
aliases: [host-header-injection, host-header, host-injection]
tags: [infrastructure, host-header, headers, server-side, edge]
---

# Host Header Injection

## When to use / when not to
Use where the app trusts the `Host` (or `X-Forwarded-Host`) to build absolute URLs:
password-reset links, email links, redirects, `<base>`/asset URLs, OAuth callbacks,
cache keys. Highest value on the **password-reset** flow. **Do not** report a reflected
Host with no security-relevant use of the value.

## Attack model
- **Asset:** links/trust the app derives from the Host (reset tokens, redirects).
- **Authority decision:** does the app use an attacker-settable Host/`X-Forwarded-Host`
  to construct a security-sensitive URL instead of a fixed allow-list?
- **Attacker input:** `Host`, `X-Forwarded-Host`, `X-Host`, dup Host, absolute URI line.
- **Expected proof:** a security email/link pointing at your host, or a redirect/SSRF
  driven by the injected Host — using your own accounts.

## Quick checks (safe, read-only first)
1. Change `Host` to `evil.example` and see if it is reflected in links/redirects.
2. Keep the real Host but add `X-Forwarded-Host: evil.example`.
3. Trigger a password reset (owned account) and inspect the reset link's domain.
4. Try dup Host headers and absolute-URI request line (`GET https://evil/ ...`).

## Payload / variant families
| Family | Example | Safe? |
|---|---|---|
| Host override | `Host: evil.example` | Yes (own acct) |
| X-Forwarded-Host | `X-Forwarded-Host: evil.example` | Yes |
| Reset-link poisoning | reset email → link host = your domain | Yes (own mailbox) |
| Dup Host / line injection | two `Host:` headers; absolute-URI request | Yes |
| Cache-key / routing abuse | combine with cache layer | Caution |
| Harvesting real users' reset tokens | — | **No** (own accounts only) |

## Bypass ladder (one variable at a time)
1. Header: `Host` → `X-Forwarded-Host` → `X-Host`/`X-Forwarded-Server` → dup Host.
2. Form: full override → `realhost:@evil` → `realhost evil` → absolute URI.
3. Sink: reflected link → reset email → redirect `Location` → `<base href>`.
4. Port/scheme: inject `:evil`, `https`→`http` to break link construction.

## Evidence to capture
- The request with the injected Host and the response/email showing the attacker domain
  in a security-relevant URL (reset link to your own mailbox, redirect, etc.).
- The flow (e.g., reset), account context (your accounts), and the resulting impact.

## False-positive traps
- Host reflected only in a non-security context (an error page title).
- Reset link that ignores Host and uses a fixed canonical domain.
- WAF/LB normalizing Host before the app sees it.
- A redirect that validates the host against an allow-list.

## Stop conditions
Stop once a security-relevant URL (reset link/redirect) is proven attacker-controlled to
your own mailbox/host. Never harvest other users' tokens. Exhaust header + form + sink
families before marking safe.

## Chain opportunities
Host injection → password-reset link to attacker domain → ATO; → SSRF via routing; →
cache poisoning. See [[password-reset]], [[email-injection]], [[ssrf]], [[cache-poisoning]],
[[account-takeover-chains]].

## References
- OWASP WSTG "Testing for Host Header Injection"; OWASP guidance (CC BY-SA).
- PortSwigger Web Security Academy — Host header attacks (summary + link only).
- MITRE CWE-644 / CWE-20 (Host header handling).

## Related skills
- [[password-reset]]
- [[ssrf]]
- [[cache-poisoning]]
