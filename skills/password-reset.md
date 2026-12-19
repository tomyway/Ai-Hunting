---
id: password-reset
name: Password Reset Abuse
phase: exploit
severity: high
aliases: [password-reset, forgot-password, reset-token]
tags: [auth, password-reset, identity, workflow, ato]
---

# Password Reset Abuse

## When to use / when not to
Use on forgot-password / reset flows — one of the highest-yield ATO surfaces. Covers
token predictability, host/link poisoning, token leakage, and flow logic. **Do not**
reset or take over accounts you do not own; use two owned accounts (victim + attacker,
both yours).

## Attack model
- **Asset:** the reset token / link that grants password change.
- **Authority decision:** is the token unguessable, bound to the right user, delivered
  only to the real owner, and single-use/expiring?
- **Attacker input:** the reset request (email param, headers), the token, the flow order.
- **Expected proof:** setting a new password for a second owned "victim" account without
  its mailbox access — via token leak, host poisoning, or logic flaw.

## Quick checks (safe, read-only first)
1. Trigger a reset for your owned account; inspect the email link (token entropy, host).
2. Host/link poisoning: `Host`/`X-Forwarded-Host: evil` → does the link point to your
   domain? (see [[host-header-injection]]).
3. Parameter tricks: `email=victim@owned&email=attacker@owned`, array `email[]=`, CC via
   header injection (see [[email-injection]]).
4. Token checks: reuse after use, no expiry, token tied to user id vs email, IDOR on the
   reset-confirm (swap user id), token in Referer/analytics leakage.

## Payload / variant families
| Family | Technique | Safe? |
|---|---|---|
| Host poisoning | `X-Forwarded-Host` → reset link to your host | Yes (own mailbox) |
| Param pollution | dual `email` params / array | Yes (own accts) |
| Token reuse/expiry | replay used/old token | Yes |
| IDOR on confirm | change `user_id` on set-password | Yes (own accts) |
| Token leak | Referer, redirect, analytics, response body | Yes |
| Predictable token | sequential/time-based token analysis | Yes |
| Resetting third-party accounts | — | **No — own accounts only** |

## Bypass ladder (one variable at a time)
1. Delivery: normal → host-poisoned link → added recipient (email injection).
2. Token: validity → reuse → expiry → predictability → leakage channel.
3. Binding: token↔user mismatch, IDOR on confirm step.
4. Flow: skip steps, reuse a logged-in reset, cross-account token swap.

## Evidence to capture
- Baseline reset email (own mailbox) vs the poisoned/leaked path.
- Proof you set a new password on the second owned account without its mailbox, and
  logged in; both accounts stated as yours.
- The exact failing control (host/token/binding/flow).

## False-positive traps
- Reset link to a canonical domain regardless of Host (safe).
- Token that is single-use and expires (correct).
- "Leak" that is your own token in your own session.
- Email enumeration that is only an info leak, not ATO.

## Stop conditions
Stop once ATO of a second owned account is proven. Never touch third-party accounts.
Exhaust delivery + token + binding + flow families before concluding the flow is safe.

## Chain opportunities
This IS the ATO chain for many programs. Combine with [[host-header-injection]],
[[email-injection]], [[idor]], [[mfa-otp]]. See [[account-takeover-chains]].

## References
- OWASP WSTG "Testing for Weak Password Change/Reset"; OWASP Forgot Password Cheat Sheet (CC BY-SA).
- PortSwigger Web Security Academy — password reset poisoning (summary + link only).
- MITRE CWE-640 (Weak Password Recovery Mechanism).

## Related skills
- [[host-header-injection]]
- [[email-injection]]
- [[account-takeover-chains]]
