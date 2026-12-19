---
id: cloud-storage
name: Cloud Storage Exposure
phase: exploit
severity: high
aliases: [cloud-storage, s3, bucket, blob-storage]
tags: [cloud, storage, s3, misconfiguration, data-exposure]
---

# Cloud Storage Exposure

## When to use / when not to
Use when the app references cloud object storage: S3/GCS/Azure Blob buckets, signed
upload/download URLs, CDN-backed user content, backups. **Do not** access or download
third-party data — prove exposure with a listing or your own uploaded marker object.

## Attack model
- **Asset:** objects in a bucket/container (user data, backups, secrets).
- **Authority decision:** are bucket/object ACLs and signed-URL scopes correctly
  restricted, or is public/cross-account read/write/list possible?
- **Attacker input:** bucket/object requests, signed-URL manipulation.
- **Expected proof:** public/unauthorized `list`, read of a non-sensitive/own object, or
  a write — scoped to avoid third-party data.

## Quick checks (safe, read-only first)
1. Find bucket names in JS, headers, URLs, DNS, and error messages ([[js-deep-analysis]]).
2. Anonymous ops (read-only first): `GET` bucket list, `HEAD` an object, check
   `?list-type=2`; for GCS/Azure the equivalent list endpoints.
3. ACL/policy: public-read? authenticated-AWS-users (any account) read/write?
4. Signed URLs: expiry, scope, parameter tampering (path/method/content-type swaps).

## Payload / variant families
| Family | Technique | Safe? |
|---|---|---|
| Public listing | anonymous bucket `list` | Yes (metadata only) |
| Public read | GET a non-sensitive/own object | Yes |
| Any-authed access | `authenticated-users` ACL from a second owned account | Caution |
| Writable bucket | PUT your own marker object | Caution (own marker, delete after) |
| Signed-URL tamper | change key/method/expiry | Yes |
| Downloading third-party PII | — | **No** (prove with listing/marker) |

## Bypass ladder (one variable at a time)
1. Op: list → head → get (own/non-sensitive) → put (own marker).
2. Identity: anonymous → any-AWS-authenticated (second owned account).
3. Signed URL: expiry → path → method → content-type → signature-version quirks.
4. Provider: S3 ↔ GCS ↔ Azure equivalents; region/vhost vs path style.

## Evidence to capture
- The request + response showing public/cross-account list/read, or your marker object
  written then removed.
- Bucket name, ACL/policy evidence, data sensitivity (describe, don't exfiltrate).

## False-positive traps
- A bucket intentionally public for static assets (no sensitive data).
- A 403 that looks like existence confirmation but grants nothing.
- Your own account's legitimate access mistaken for a misconfig.
- Signed URL working because it hasn't expired (by design).

## Stop conditions
Stop at one proven unauthorized list/read (non-sensitive) or own-marker write. Never
download or expose third-party PII; delete any marker you write. Exhaust op + identity +
signed-URL families before marking safe.

## Chain opportunities
Public bucket → secrets/backups → credential reuse → deeper compromise; writable bucket
→ stored XSS/supply-chain of hosted JS. See [[cloud-iam]], [[js-deep-analysis]], [[ssrf]].

## References
- OWASP WSTG cloud / configuration testing; cloud provider hardening docs (CC BY-SA where applicable).
- MITRE CWE-732 (Incorrect Permission Assignment for Critical Resource).
- Public disclosed bucket-exposure reports (paraphrased patterns only).

## Related skills
- [[cloud-iam]]
- [[ssrf]]
- [[js-deep-analysis]]
