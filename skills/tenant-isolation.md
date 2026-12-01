---
id: tenant-isolation
name: Tenant Isolation
phase: exploit
severity: high
aliases: [tenant-isolation, multi-tenancy, cross-tenant]
tags: [authz, tenant, multi-tenant, access-control, data-exposure]
---

# Tenant Isolation (Cross-Tenant Access)

## When to use / when not to
Use on any multi-tenant/B2B SaaS where data is partitioned by org/workspace/account:
org-scoped resources, shared integrations, invitations, billing, exports, and
tenant-scoped IDs. **Do not** reduce this to single-object IDOR — test boundary
enforcement across the whole tenant surface. Use two owned tenants.

## Attack model
- **Asset:** another tenant's data and actions (the core SaaS trust boundary).
- **Authority decision:** is every resource access scoped to the caller's tenant on the
  server, or only by a client-supplied tenant/org id?
- **Attacker input:** tenant/org/workspace identifiers, cross-tenant object ids, shared
  resource references.
- **Expected proof:** reading or acting on Tenant B's data while authenticated to
  Tenant A — with two owned tenants.

## Quick checks (safe, read-only first)
1. Create two owned tenants (A attacker, B victim); record their ids and a few object ids.
2. From Tenant A, reference Tenant B's object ids (IDOR-style) and B's `org_id`/
   `workspace_id` in headers/params/body.
3. Test tenant-scoping of: GET resources, exports/reports, member lists, integrations,
   invitations, billing, search, and GraphQL node lookups.
4. Swap only the tenant id while keeping A's session; compare to B's own baseline.

## Payload / variant families
| Family | Technique | Safe? |
|---|---|---|
| Cross-tenant IDOR | A requests B's object id | Yes (own tenants) |
| Tenant header/param swap | `X-Org-Id`/`workspace=B` with A's session | Yes |
| Shared-resource leak | integration/file/export visible across tenants | Yes |
| Invitation/role abuse | invite self into B, or escalate in B | Caution (own) |
| GraphQL node() cross-tenant | global node id from B | Yes |
| Search/index bleed | A's search returns B's records | Yes |
| Acting on a real other customer | — | **No — own tenants only** |

## Bypass ladder (one variable at a time)
1. Identifier: object id → `org_id`/`tenant_id` param → header → JWT/claim tenant.
2. Surface: read → list/search → export → write/action across tenants.
3. Channel: REST → GraphQL `node()` → webhook/integration → file/CDN link.
4. Binding: is tenant from the session/token (safe) or client-supplied (unsafe)?

## Evidence to capture
- Tenant B's own baseline vs Tenant A retrieving/acting on the same resource.
- The identifier that was trusted from the client; both tenants stated as yours.
- Scope of exposure (one object vs entire tenant) and sensitivity.

## False-positive traps
- Intentionally shared/public resources (templates, public profiles).
- A 200 returning empty/filtered data (no actual cross-tenant content).
- Your own two tenants confused — keep A/B explicit.
- An id that is global-but-non-sensitive by design.

## Stop conditions
Stop at one proven cross-tenant read or action (own tenants). Do not touch real
customers. Exhaust identifier + surface + channel families; cross-tenant is high-impact,
so document scope precisely.

## Chain opportunities
Tenant isolation break → mass cross-tenant data exposure → critical; combine with
mass-assignment (`tenant_id`) and BFLA for cross-tenant admin actions. See [[idor]],
[[bfla]], [[mass-assignment]], [[business-logic]].

## References
- OWASP API Security Top 10 — API1 (BOLA) / multi-tenancy; OWASP authz guidance (CC BY-SA).
- PortSwigger Web Security Academy — access control (summary + link only).
- MITRE CWE-639 / CWE-284 (Improper Access Control).

## Related skills
- [[idor]]
- [[bfla]]
- [[mass-assignment]]
