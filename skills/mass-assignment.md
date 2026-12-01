---
id: mass-assignment
name: Mass Assignment
phase: exploit
severity: high
aliases: [mass-assignment, autobinding, parameter-binding]
tags: [authz, mass-assignment, api, objects, privilege-escalation]
---

# Mass Assignment (Autobinding)

## When to use / when not to
Use on every write endpoint that binds a request body to an object: profile/settings
update, registration, create/update resource, JSON/GraphQL mutations. **Do not** limit
to visible fields — the bug is extra fields the server binds but the UI never sends.

## Attack model
- **Asset:** object attributes the user should not control (`role`, `isAdmin`,
  `balance`, `verified`, `tenant_id`, `price`, `owner_id`).
- **Authority decision:** does the server bind only an allow-list, or blindly bind all
  request fields to the model?
- **Attacker input:** extra JSON/form fields added to a legitimate write.
- **Expected proof:** a privileged/forbidden attribute changed via an extra field, with
  a real effect — on your owned object/account.

## Quick checks (safe, read-only first)
1. Read an object (GET) to learn its full field set; note privileged attributes.
2. On the update/create request, add those fields: `{"role":"admin"}`, `{"verified":true}`,
   `{"balance":1}`, `{"tenant_id":"other"}` — on YOUR object first.
3. Re-read the object to confirm the attribute actually changed server-side.
4. Try nested/related objects and GraphQL input fields the schema exposes.

## Payload / variant families
| Family | Added field | Safe? |
|---|---|---|
| Privilege flag | `"role":"admin"`, `"isAdmin":true` | Yes (own acct, revert) |
| State flag | `"verified":true`, `"approved":true` | Yes |
| Ownership | `"owner_id":<you>`, `"tenant_id":<other>` | Caution (own objects) |
| Economic | `"price":0`, `"balance":+` | Caution (test/own) |
| Nested object | `"user":{"role":"admin"}` | Yes |
| GraphQL input | extra mutation input fields | Yes |
| Modifying others' objects | — | **No** (own objects only) |

## Bypass ladder (one variable at a time)
1. Field name: guess from GET response → schema/JS → common conventions.
2. Shape: flat → nested → array → GraphQL input type.
3. Content-type: JSON → form → multipart (different binders).
4. Endpoint: update → create (create often binds more) → import/bulk.

## Evidence to capture
- The GET showing the field set, the write with the extra field, and the GET proving
  the privileged attribute changed server-side (before/after).
- Owned-object context; the concrete impact (role/state/economic/ownership).

## False-positive traps
- The field is echoed back but not persisted (re-read to confirm).
- A read-only field the server ignores silently (no change).
- Changing a field you were already allowed to change.
- A 200 with validation that actually dropped the extra field.

## Stop conditions
Stop at one proven privileged-attribute change via mass assignment on your own object.
Revert state you change. Exhaust field-name + shape + content-type + endpoint families
before marking safe.

## Chain opportunities
Mass assignment → self privilege-escalation to admin → BFLA actions; `tenant_id`
binding → cross-tenant; `price/balance` → payment abuse. See [[bfla]],
[[tenant-isolation]], [[business-logic]], [[idor]].

## References
- OWASP API Security Top 10 — API6 (Mass Assignment); OWASP Mass Assignment Cheat Sheet (CC BY-SA).
- PortSwigger Web Security Academy — mass assignment / access control (summary + link only).
- MITRE CWE-915 (Improperly Controlled Modification of Dynamically-Determined Object Attributes).

## Related skills
- [[bfla]]
- [[tenant-isolation]]
- [[business-logic]]
