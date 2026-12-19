---
id: ldap-injection
name: LDAP Injection
phase: exploit
severity: high
aliases: [ldap-injection, ldap, ldapi]
tags: [injection, ldap, directory, auth, enterprise]
---

# LDAP Injection

## When to use / when not to
Use when input reaches an LDAP/AD query: enterprise login, user/group search,
address-book lookups, SSO/directory features, and admin user-management. **Do not**
use where the directory layer uses parameterized binds with strict escaping proven
in place, or where input is a fixed enum.

## Attack model
- **Asset:** directory records, authentication decisions, group/role membership.
- **Authority decision:** is input concatenated into an LDAP filter without escaping
  the special set `( ) * \ / NUL`?
- **Attacker input:** LDAP filter metacharacters and boolean clauses.
- **Expected proof:** authentication bypass, altered result set (more/fewer records),
  or blind boolean inference — shown server-side.

## Quick checks (safe, read-only first)
1. Baseline a normal search/login.
2. Send `*` in a search field — a sudden "all records" result is a strong signal.
3. Filter-breakout login probe: `*)(uid=*))(|(uid=*` and `admin)(&)` on a test acct.
4. Boolean oracle: `)(cn=*)` vs `)(cn=zzzz)` and compare result counts.
5. Wildcard-only inference: `a*`, `b*` to confirm prefix matching (don't enumerate all).

## Payload / variant families
| Family | Example | Safe? |
|---|---|---|
| Wildcard | `*` , `admin*` | Yes (read-only search) |
| Filter breakout | `*)(uid=*))(|(uid=*` | Yes (test acct) |
| Always-true | `*)(|(1=1` , `)(&)` | Yes |
| Boolean oracle | `)(cn=*)` vs `)(cn=zzzz)` | Yes |
| Blind char inference | `)(userPassword=a*)` prove one char | Yes (prove, don't dump) |
| Full attribute dumping loops | — | **No** (data exfil) |

## Bypass ladder (one variable at a time)
1. Context: close the current filter clause, then inject (`)`, `*)` variants).
2. Logic: AND `(&...)` vs OR `(|...)` to widen/narrow the set.
3. Escaping gaps: test which of `( ) * \` are filtered; use the unfiltered ones.
4. Encoding: hex-escape (`\2a` for `*`) where literal is blocked.
5. Oracle: result-count diff → auth bypass → blind attribute inference.

## Evidence to capture
- Baseline vs injected request/response with result-count or auth-state change.
- The exact filter breakout string; account/role; endpoint and method.
- For authz: proof that another user's/group's data became reachable.

## False-positive traps
- `*` legitimately meaning "match all" in an intended search (expected behavior).
- Empty result both ways (field ignored).
- Generic 500 from malformed filter without any authority change.
- A search that is already scoped server-side by the caller's identity.

## Stop conditions
Stop at one proven auth bypass or one stable result/boolean differential. Do not
enumerate the whole directory or brute attributes. Exhaust context + logic + escaping
families before concluding safe.

## Chain opportunities
LDAP injection → login bypass → privileged directory account → AD/enterprise foothold;
group-filter injection → role/permission escalation. See [[auth-bypass]], [[idor]],
[[bfla]].

## References
- OWASP WSTG "Testing for LDAP Injection"; OWASP LDAP Injection Prevention Cheat Sheet (CC BY-SA).
- MITRE CWE-90 (Improper Neutralization of Special Elements used in an LDAP Query).
- PayloadsAllTheThings — LDAP Injection (MIT, keep notice).

## Related skills
- [[auth-bypass]]
- [[idor]]
- [[sqli]]
