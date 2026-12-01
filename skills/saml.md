---
id: saml
name: SAML Security
phase: exploit
severity: high
aliases: [saml, saml-sso, saml-injection]
tags: [auth, saml, sso, identity, xml]
---

# SAML Security

## When to use / when not to
Use on SAML SSO flows: enterprise login, IdP-initiated/SP-initiated SSO, `SAMLResponse`
POST bindings, metadata endpoints. **Do not** test where you have no owned IdP/test
account, and never forge assertions for real third-party identities.

## Attack model
- **Asset:** the authentication decision (who the SP believes you are).
- **Authority decision:** does the SP verify the assertion signature correctly, bind it
  to the right audience/recipient, and reject tampering?
- **Attacker input:** a modified `SAMLResponse` (XML) from your owned account.
- **Expected proof:** authenticating as a different user/role via a tampered-but-accepted
  assertion — demonstrated with two owned accounts.

## Quick checks (safe, read-only first)
1. Decode your own `SAMLResponse` (base64 → XML); map `Issuer`, `Subject/NameID`,
   `Conditions` (Audience), `Signature` scope.
2. Signature-strip: remove `<Signature>` and see if the SP still accepts (XSW class).
3. XML Signature Wrapping (XSW): relocate the signed element and inject an unsigned
   assertion with a different `NameID` (your second owned account).
4. Comment/entity tricks in `NameID` (`admin<!---->@x`), and XXE in the parser (see [[xxe]]).

## Payload / variant families
| Family | Technique | Safe? |
|---|---|---|
| Signature exclusion | strip `<Signature>` | Yes (own acct) |
| XSW (1–8) | wrap/relocate signed vs evaluated element | Yes (own acct) |
| NameID tamper | change `NameID` to another owned identity | Yes (own accts) |
| Comment injection | `admin<!---->@corp` canonicalization gap | Yes |
| Audience/recipient reuse | replay to another SP/audience | Caution |
| XXE / DTD in assertion | external entity in the XML | Yes (per [[xxe]]) |
| Forging a real third-party identity | — | **No — never** |

## Bypass ladder (one variable at a time)
1. Signature: present → stripped → wrapped (XSW variants in turn).
2. Identity field: `NameID` → attribute statements (role/group).
3. Canonicalization: comment injection, whitespace, namespace tricks.
4. Binding: POST → redirect; IdP-initiated vs SP-initiated.
5. Parser: entities/DTD (combine with [[xxe]]).

## Evidence to capture
- The original (signed) assertion and your tampered version (diff).
- The SP response granting a session as the altered identity, with both owned accounts
  shown; the exact XSW/strip technique.

## False-positive traps
- SP rejects the tampered assertion (correct behavior — no finding).
- You changed a field that is not actually trusted by the SP.
- A dev IdP with signing disabled only in a non-prod config.
- Session granted still maps to your real account (no identity change).

## Stop conditions
Stop once you authenticate as a different owned identity via a tampered-accepted
assertion. Never forge real users. Exhaust signature + identity-field + canonicalization
families before concluding the SP is safe.

## Chain opportunities
SAML tamper → authenticate as admin/other tenant → full ATO / cross-tenant access;
XXE-in-SAML → file read/SSRF. See [[xxe]], [[account-takeover-chains]], [[tenant-isolation]].

## References
- OWASP WSTG SAML / SSO testing; OWASP SAML Security Cheat Sheet (CC BY-SA).
- PortSwigger Web Security Academy — SAML / XML signature wrapping (summary + link only).
- MITRE CWE-347 (Improper Verification of Cryptographic Signature).

## Related skills
- [[xxe]]
- [[account-takeover-chains]]
- [[oauth]]
