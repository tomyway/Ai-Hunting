---
id: session-management
name: Session Management
phase: exploit
severity: medium
aliases: [session-management, session, session-fixation]
tags: [auth, session, cookies, identity, tokens]
---

# Session Management

## When to use / when not to
Use to test how sessions/tokens are issued, protected, rotated, and revoked: cookie
flags, fixation, invalidation on logout/reset, concurrent sessions, token entropy,
and binding. **Do not** steal real users' sessions — reason over your own sessions
and cookies.

## Attack model
- **Asset:** the session/token that represents authentication.
- **Authority decision:** is the token unpredictable, transport-protected, rotated on
  privilege change, and revoked on logout/reset?
- **Attacker input:** cookie/token values, the login/logout/reset lifecycle.
- **Expected proof:** a session surviving when it must not (post-logout/reset), a fixed
  session accepted, or a predictable/forgeable token — on owned accounts.

## Quick checks (safe, read-only first)
1. Cookie flags: `Secure`, `HttpOnly`, `SameSite`, scope/path; token entropy/structure.
2. Fixation: set a known session pre-login; does it stay valid post-login (no rotation)?
3. Invalidation: log out / change password; does the OLD session token still work?
4. Concurrency: multiple active sessions; does reset/logout kill all or just one?
5. Binding: does the token survive IP/UA change when it claims to bind them?

## Payload / variant families
| Family | Technique | Safe? |
|---|---|---|
| Missing rotation (fixation) | reuse pre-login session id after auth | Yes (own) |
| No invalidation | old token valid after logout/reset | Yes (own) |
| Weak flags | missing HttpOnly/Secure/SameSite | Yes |
| Predictable token | structure/entropy analysis | Yes |
| Over-long lifetime | token valid indefinitely | Yes |
| Cross-device non-revocation | reset doesn't kill other sessions | Yes (own) |
| Hijacking a real user's session | — | **No** |

## Bypass ladder (one variable at a time)
1. Lifecycle event: login (rotation?) → logout → password reset → privilege change.
2. Token property: flags → entropy → lifetime → binding (IP/UA/device).
3. Scope: single session → concurrent sessions → cross-device revocation.
4. Transport: HTTPS-only? leaked over HTTP/Referer/logs?

## Evidence to capture
- The token/cookie (redacted) and flags; the lifecycle request/response showing the
  failing control (e.g., old token returns 200 on a protected endpoint after logout).
- Owned-account context; before/after state for the lifecycle event.

## False-positive traps
- "Remember me" long-lived token that is by design and revocable.
- A logout that invalidates server-side even if the cookie still exists locally.
- SameSite=Lax default masking a theoretical issue with no real impact.
- Your own second session mistaken for a hijack.

## Stop conditions
Stop at one proven lifecycle failure (no rotation/invalidation) or a forgeable/
predictable token, on owned accounts. Never hijack real sessions. Exhaust lifecycle +
token-property families before marking safe.

## Chain opportunities
Session fixation + a login CSRF → ATO; no-invalidation + a leaked old token → persistent
access; weak flags + XSS → session theft. See [[csrf]], [[dom-xss-sinks]], [[jwt]],
[[account-takeover-chains]].

## References
- OWASP WSTG "Session Management Testing"; OWASP Session Management Cheat Sheet (CC BY-SA).
- PortSwigger Web Security Academy — session fixation / handling (summary + link only).
- MITRE CWE-384 (Session Fixation), CWE-613 (Insufficient Session Expiration).

## Related skills
- [[jwt]]
- [[csrf]]
- [[account-takeover-chains]]
