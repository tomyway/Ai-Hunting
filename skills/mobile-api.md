---
id: mobile-api
name: Mobile API Testing
phase: exploit
severity: medium
aliases: [mobile-api, mobile, api-mobile]
tags: [mobile, api, endpoints, authz, secrets]
---

# Mobile API Testing

## When to use / when not to
Use when the app has a mobile client talking to an API: mobile-only endpoints, different
auth (API keys, OAuth device flow), weaker server-side checks than web, and secrets baked
into the app package. **Do not** stop at the app binary — the real surface is the backend
API the app calls, tested like any API with these mobile-specific angles.

## Attack model
- **Asset:** the mobile backend API (often broader trust than web) and embedded secrets.
- **Authority decision:** does the API enforce authz server-side regardless of client,
  and avoid trusting client-only checks or baked-in secrets?
- **Attacker input:** direct API requests (bypassing the app), extracted keys/endpoints.
- **Expected proof:** an authz/IDOR/mass-assignment effect on the mobile API, or a usable
  secret extracted from the package — with owned accounts.

## Quick checks (safe, read-only first)
1. Capture mobile traffic (proxy with the app's cert, or a test device you own) to list
   endpoints, auth headers, and API base.
2. Static: extract strings/resources from your own copy of the APK/IPA for API keys,
   endpoints, secrets, and feature flags (read-only).
3. Replay mobile API calls directly (outside the app) — are web-side protections (CSRF,
   rate-limit, authz) missing on the mobile API?
4. Apply the standard API skills to mobile endpoints: [[idor]], [[bfla]],
   [[mass-assignment]], [[auth-bypass]].

## Payload / variant families
| Family | Technique | Safe? |
|---|---|---|
| Direct API replay | call mobile endpoints without the app | Yes (own acct) |
| Secret extraction | strings/resources from your own app package | Yes |
| Client-check bypass | server trusts a client-only flag (jailbreak/root/debug) | Yes |
| Weaker mobile authz | IDOR/BFLA present on mobile API but not web | Yes (own accts) |
| Cert pinning bypass | on your own test device to observe traffic | Yes (own device) |
| Tampering real users' data | — | **No** (own accounts) |

## Bypass ladder (one variable at a time)
1. Surface: web API → mobile-only endpoints → legacy/versioned mobile paths.
2. Auth: session → API key/bearer → device/OAuth flow weaknesses.
3. Trust: server-enforced vs client-only (root/jailbreak/debug flags).
4. Handoff: each mobile endpoint → the matching API/authz skill.

## Evidence to capture
- The mobile API request/response (captured on your own device/proxy), the extracted
  secret (prefix/location in your own package), and the authz effect with owned accounts.
- Whether the mobile API is weaker than web for the same function.

## False-positive traps
- A "secret" that is a public client id / publishable key.
- Traffic from your own authorized session mistaken for a bypass.
- Cert-pinning bypass on your own device read as a server flaw.
- An endpoint that 401s when called directly (authz actually enforced).

## Stop conditions
Stop at one proven mobile-API authz effect or a usable extracted secret, with owned
accounts/devices. Never touch third-party data. Exhaust surface + auth + trust families,
then mark safe.

## Chain opportunities
Mobile API weaker authz → IDOR/BFLA/mass-assignment → data/privilege; baked secret →
API/cloud access. See [[idor]], [[bfla]], [[mass-assignment]], [[cloud-iam]].

## References
- OWASP MASVS / MASTG (Mobile App Security Verification/Testing) (CC BY-SA).
- OWASP API Security Top 10 (applied to mobile backends).
- MITRE CWE-200 / CWE-798 (hardcoded credentials).

## Related skills
- [[idor]]
- [[bfla]]
- [[api-testing]]
