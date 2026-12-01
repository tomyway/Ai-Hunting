---
id: account-takeover-chains
name: Account Takeover Chains
phase: exploit
severity: critical
aliases: [account-takeover-chains, ato, account-takeover]
tags: [auth, ato, identity, chain, high-impact]
---

# Account Takeover (ATO) Chains

## When to use / when not to
Use as the **chaining/validation lens** whenever a primitive could end in full control
of another user's account. It ties together reset, MFA, OAuth, email, session, IDOR,
and XSS primitives into a demonstrated takeover. **Do not** take over accounts you do
not own — always victim+attacker are two of **your** accounts.

## Attack model
- **Asset:** full control of a target account (login, data, actions).
- **Authority decision:** can a chain move you from attacker position to authenticated-
  as-victim, end to end?
- **Attacker input:** the composed steps of the chosen primitives.
- **Expected proof:** logging in as (or acting fully as) a second owned "victim" account
  via the chain, reproduced.

## Quick checks (safe, read-only first)
1. Inventory ATO primitives found so far (reset, MFA, email, OAuth, session, IDOR, XSS).
2. For each, ask: does it change *credentials*, *email*, *session*, or *recovery*?
3. Draft the shortest chain to "authenticated as victim" and test it on owned accounts.
4. Verify end-to-end (not just a mid-step signal).

## Payload / variant families
| Chain | Composition | Safe? |
|---|---|---|
| Reset poisoning ATO | host/email injection → reset link → set victim password | Yes (own accts) |
| Email-change ATO | IDOR/CSRF on change-email → verify to attacker inbox → reset | Yes |
| OAuth linking ATO | pre-account-link / `state` flaw → attacker logs in as victim | Yes |
| MFA-strip ATO | credential + MFA bypass → full access | Yes |
| Stored-XSS ATO | XSS in admin/victim context → session/token theft | Yes (own) |
| Session fixation ATO | fix session + login CSRF | Yes |
| Any against real users | — | **No — own accounts only** |

## Bypass ladder (one variable at a time)
1. Entry primitive: pick the most reliable (reset/email/OAuth/MFA/XSS).
2. Identity pivot: change what the account trusts (password/email/recovery/session).
3. Verification step: find the weakest link (token binding, inbox control, MFA).
4. Close the loop: log in as victim; if blocked, swap one primitive and retry.

## Evidence to capture
- The full ordered chain (each request/response), with both accounts clearly yours.
- The final proof: authenticated session / sensitive action as the victim account.
- A one-line attacker-capability statement: "As an attacker I can take over any
  account by ...". Impact + preconditions + limitations.

## False-positive traps
- A chain that only works self→self (no cross-account effect).
- A mid-step signal mistaken for takeover (prove the final login).
- A step requiring info only the real victim has (not attacker-reachable).
- Preconditions that are out of scope or unrealistic.

## Stop conditions
Stop at one fully demonstrated takeover of a second owned account. Never target real
users. If no primitive composes to end-to-end ATO, record the partial chains as leads.

## Chain opportunities
This skill *is* the chain board. Pull from [[password-reset]], [[mfa-otp]], [[oauth]],
[[email-injection]], [[session-management]], [[idor]], [[dom-xss-sinks]], [[saml]].

## References
- OWASP WSTG authentication/identity sections; OWASP ATO guidance (CC BY-SA).
- PortSwigger Web Security Academy — authentication / OAuth / account takeover (summary + link only).
- MITRE CWE-287 / CWE-640 and public disclosed ATO reports (paraphrased patterns only).

## Related skills
- [[password-reset]]
- [[mfa-otp]]
- [[oauth]]
