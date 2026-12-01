---
id: nosql-injection
name: NoSQL Injection
phase: exploit
severity: high
aliases: [nosql-injection, nosql, nosqli]
tags: [injection, nosql, database, api, auth]
---

# NoSQL Injection

## When to use / when not to
Use when input reaches a NoSQL store (MongoDB, CouchDB, Firebase, DynamoDB,
Elasticsearch) — JSON login bodies, search/filter APIs, `find`/`where` queries, and
any endpoint that accepts structured JSON operators. **Do not** use where input is
strictly coerced to a scalar and never interpreted as a query operator/object.

## Attack model
- **Asset:** records in the NoSQL store, authentication decisions, tenant boundaries.
- **Authority decision:** can attacker input inject query operators (`$ne`, `$gt`,
  `$where`, `$regex`) or change the query's shape?
- **Attacker input:** JSON object/operator injection, or string-context operators.
- **Expected proof:** authentication bypass, boolean/blind data differential, or
  unauthorized record retrieval — each shown server-side.

## Quick checks (safe, read-only first)
1. Baseline a normal query/login with valid-shaped input.
2. Operator injection in JSON: `{"user":"admin","pass":{"$ne":null}}` — auth bypass oracle.
3. Boolean differential: `{"$gt":""}` vs `{"$gt":"zzzz"}` on a filter.
4. `$regex` oracle: `{"pass":{"$regex":"^a"}}` to confirm char-by-char inference (do
   not actually dump credentials — prove one char then stop).
5. String context: `' || '1'=='1`, `admin'||''=='`.

## Payload / variant families
| Family | Example | Safe? |
|---|---|---|
| Operator auth bypass | `{"username":"admin","password":{"$ne":1}}` | Yes (own/test acct first) |
| Comparison | `{"$gt":""}`, `{"$gte":""}` | Yes |
| Regex oracle | `{"$regex":"^a"}` | Yes (prove oracle, don't dump) |
| `$where` JS | `{"$where":"sleep(5000)"}` time oracle | Caution (read-only timing) |
| Array/type confusion | `user[$ne]=1` (query-string form) | Yes |
| Mass extraction loops | automated full-field regex dumping | **No** (data exfil) |

## Bypass ladder (one variable at a time)
1. Shape: scalar → object operator (`{"$ne":...}`) → nested operator.
2. Transport: JSON body → query-string bracket notation (`param[$ne]=`) → form.
3. Operator: `$ne` → `$gt`/`$regex` → `$where` (JS) where enabled.
4. Content-type: `application/json` → `x-www-form-urlencoded` to flip parsing.
5. Oracle: auth bypass → boolean diff → time-based (`$where sleep`).

## Evidence to capture
- Baseline request/response; the injected request/response showing bypass or a
  stable boolean/time differential.
- Which operator worked, the parsed query shape (if inferable), account/role/tenant.
- For authz impact: proof across 2+ accounts/tenants.

## False-positive traps
- `{"$ne":null}` returning the same page because the endpoint ignores the field.
- Error-based 500s that are generic validation, not query execution.
- `$where sleep` latency confused with a slow endpoint — use controls.
- Reflected operator in an echo with no query effect.

## Stop conditions
Stop at one proven auth bypass or one stable data-differential oracle. Do not loop a
`$regex` to extract full secrets or dump collections. Exhaust shape + transport +
operator families before marking not-applicable.

## Chain opportunities
NoSQLi → authentication bypass → account/tenant takeover; `$where` JS → server-side
code execution on some stacks; filter injection → cross-tenant record access. See
[[auth-bypass]], [[idor]], [[tenant-isolation]], [[api-testing]].

## References
- OWASP WSTG "Testing for NoSQL Injection"; OWASP NoSQL/Injection guidance (CC BY-SA).
- PortSwigger Web Security Academy — NoSQL injection (summary + link only).
- MITRE CWE-943 (Improper Neutralization of Special Elements in Data Query Logic).
- PayloadsAllTheThings — NoSQL Injection (MIT, keep notice).

## Related skills
- [[auth-bypass]]
- [[idor]]
- [[api-testing]]
- [[sqli]]
