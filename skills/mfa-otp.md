---
id: mfa-otp
name: MFA / OTP Bypass
phase: exploit
severity: high
aliases: [mfa-otp, mfa, otp, 2fa]
tags: [auth, mfa, otp, identity, workflow]
---

# MFA / OTP Bypass

## When to use / when not to
Use on any second-factor step: login OTP, SMS/email/TOTP codes, push approval, and
"verify device" flows. **Do not** brute-force codes against real accounts or bombard
real users' phones — use owned accounts and minimal, in-scope attempts.

## Attack model
- **Asset:** the MFA gate protecting the account.
- **Authority decision:** is the second factor actually enforced server-side on the
  state transition to "authenticated", for every path?
- **Attacker input:** the OTP step's requests/parameters/flow order.
- **Expected proof:** reaching the authenticated state without a valid second factor,
  on your owned account.

## Quick checks (safe, read-only first)
1. After password, inspect the post-MFA request; try replaying the pre-MFA session
   token directly against a protected endpoint (is MFA enforced only on the UI?).
2. Response/flow manipulation: change `"mfa":false`/`"verified":true`, drop the OTP
   step, or navigate straight to the post-login URL.
3. Code reuse / non-expiry: does an old or already-used code still work? (one check).
4. Missing rate-limit: a *small* number of wrong codes — stop at the signal, no brute.
5. Alternate path: does a mobile/API/legacy endpoint skip MFA?

## Payload / variant families
| Family | Technique | Safe? |
|---|---|---|
| Step skip | go straight to post-MFA endpoint with pre-MFA token | Yes (own acct) |
| Response tamper | flip `verified/mfa` flags client→server | Yes |
| Code reuse / no-expiry | replay a prior/used OTP | Yes (own) |
| Backup/alternate flow | recovery code, "trust device", SSO, API path | Yes |
| Race on verify | concurrent verify requests | Caution (own acct) |
| Rate-limit probe | a few wrong codes to detect limiting | Yes (minimal) |
| Brute-forcing live codes | — | **No** (abuse) |

## Bypass ladder (one variable at a time)
1. Enforcement point: UI-only vs server-enforced per endpoint.
2. Flow: full flow → step skip → direct post-login navigation.
3. State: fresh code → reused code → expired code → sibling account's code.
4. Path: web → mobile/API → legacy/SSO → "remember device".
5. Concurrency: single verify → race (limited).

## Evidence to capture
- Baseline (proper MFA) vs the bypass request/response reaching authenticated state.
- Which control failed (enforcement/expiry/rate-limit/alternate path); owned-account context.
- The protected resource reached post-bypass.

## False-positive traps
- A "trusted device" cookie you legitimately set earlier (expected skip).
- Partial token that still can't access protected data.
- UI skip that the server rejects on the actual data request.
- Your own valid session mistaken for a bypass.

## Stop conditions
Stop at one proven authenticated-state reach without a valid factor (own account).
Never brute live codes or spam real users. Exhaust enforcement + flow + state + path
families before concluding MFA is sound.

## Chain opportunities
MFA bypass → full account access → ATO; combine with password-reset or credential
leak for complete takeover. See [[password-reset]], [[auth-bypass]],
[[account-takeover-chains]], [[race-condition]].

## References
- OWASP WSTG authentication / MFA testing; OWASP MFA guidance (CC BY-SA).
- PortSwigger Web Security Academy — 2FA bypass (summary + link only).
- MITRE CWE-287 / CWE-308 (Improper / single-factor authentication).

## Related skills
- [[password-reset]]
- [[auth-bypass]]
- [[account-takeover-chains]]
