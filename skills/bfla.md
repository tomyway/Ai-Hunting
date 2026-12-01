---
id: bfla
name: Broken Function-Level Authorization
phase: exploit
severity: high
aliases: [bfla, broken-function-level-authorization, function-level-authz]
tags: [authz, bfla, api, access-control, privilege-escalation]
---

# Broken Function-Level Authorization (BFLA)

## When to use / when not to
Use on every privileged or role-gated *action/function*: admin endpoints, moderation,
user-management, config, bulk operations, and any method the UI hides from lower roles.
Distinct from IDOR (object access) — BFLA is about *operations* a role shouldn't invoke.
**Do not** skip method/role matrixing; that is where BFLA hides.

## Attack model
- **Asset:** privileged functions (create/modify/delete/approve/admin actions).
- **Authority decision:** does the server check the caller's *role/permission* for the
  *function*, not just authentication?
- **Attacker input:** the request to a privileged function as a lower/other role.
- **Expected proof:** a low-privileged (or other-role) account successfully invoking a
  function it must not — shown across 2 owned accounts/roles.

## Quick checks (safe, read-only first)
1. Enumerate privileged functions from JS/API docs/UI-for-admins (see [[js-deep-analysis]]).
2. As a low-priv account, call the admin/privileged endpoint directly (it may be only
   UI-hidden). Prefer non-destructive methods first (GET/read actions).
3. Method swap: `GET`→`POST`/`PUT`/`DELETE`/`PATCH`; try `X-HTTP-Method-Override`.
4. Role/header tricks: `X-Original-URL`, path case, trailing slash, `/admin/..;/`.

## Payload / variant families
| Family | Technique | Safe? |
|---|---|---|
| Direct call | low-priv hits admin endpoint | Yes (read first) |
| Method override | verb swap / `X-HTTP-Method-Override` | Yes (non-destructive) |
| Path confusion | `/admin/..;/`, case, encoded slash | Yes |
| Header role spoof | `X-Forwarded-For`, `X-Original-URL`, role headers | Yes |
| Mass/bulk function | invoke batch/privileged op as user | Caution (own data) |
| Destructive admin ops on shared data | — | **No** (use own test objects) |

## Bypass ladder (one variable at a time)
1. Access: UI-hidden → direct URL → method swap → override header.
2. Routing: canonical → path-normalization gaps → proxy header confusion.
3. Role: anon → user → other-role → almost-admin, one step at a time.
4. Scope: read function → create → modify → delete (prefer read/own-object proof).

## Evidence to capture
- Baseline (privileged account can) vs low-priv account invoking the same function
  successfully; both accounts/roles stated.
- The function's effect (state change on YOUR test object), endpoint, method.
- Why it is a role failure (the server performed the privileged action for a non-priv caller).

## False-positive traps
- Endpoint returns 200 but the action was not actually performed (check effect).
- The low-priv account legitimately has that permission.
- A soft 403 page returned with 200 status (read the body/effect).
- "Admin" endpoint that re-checks and returns empty/forbidden data.

## Stop conditions
Stop at one proven privileged-function invocation by a non-privileged owned account.
Avoid destructive ops on shared data — prove on your own objects. Exhaust access +
routing + role families before marking the function safe.

## Chain opportunities
BFLA → privilege escalation → admin takeover → mass data/action abuse; combine with
IDOR for object+function control. See [[idor]], [[mass-assignment]], [[tenant-isolation]],
[[business-logic]].

## References
- OWASP API Security Top 10 — API5 Broken Function Level Authorization; OWASP WSTG authz (CC BY-SA).
- PortSwigger Web Security Academy — access control (summary + link only).
- MITRE CWE-285 / CWE-862 (Missing Authorization).

## Related skills
- [[idor]]
- [[mass-assignment]]
- [[tenant-isolation]]
