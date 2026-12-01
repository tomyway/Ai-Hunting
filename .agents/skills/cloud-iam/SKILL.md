---
id: cloud-iam
name: Cloud IAM & Metadata
phase: exploit
severity: high
aliases: [cloud-iam, iam, metadata-service, instance-metadata]
tags: [cloud, iam, metadata, credentials, ssrf]
---

# Cloud IAM & Metadata Abuse

## When to use / when not to
Use when an SSRF or server-side fetch can reach a cloud metadata service, or when
leaked keys/roles appear: EC2/GCP/Azure metadata (`169.254.169.254`), overly broad IAM,
exposed access keys. **Do not** use leaked/assumed credentials beyond the minimal
identity proof — never enumerate or modify real cloud resources.

## Attack model
- **Asset:** cloud credentials and the permissions they carry.
- **Authority decision:** is the metadata service reachable from a request-driven fetch,
  and are IAM roles least-privilege?
- **Attacker input:** an SSRF target or a discovered key.
- **Expected proof:** retrieval of a credential/identity token via metadata (through an
  in-scope SSRF), or a minimal `whoami`-style identity call — nothing further.

## Quick checks (safe, read-only first)
1. If SSRF exists ([[ssrf]]): target `http://169.254.169.254/latest/meta-data/` (IMDSv1)
   or the IMDSv2 token flow; GCP `metadata.google.internal` with `Metadata-Flavor`; Azure
   `169.254.169.254/metadata/instance?api-version=...` with the required header.
2. For leaked keys: a single identity call only — AWS `sts get-caller-identity`, GCP
   `tokeninfo`, Azure `az account show`-equivalent — to prove validity.
3. Check IMDSv2 enforcement (IMDSv1 reachable = weaker posture).
4. Stop at identity proof; do not list/modify resources.

## Payload / variant families
| Family | Technique | Safe? |
|---|---|---|
| Metadata via SSRF | fetch meta-data/iam creds endpoint | Caution (in-scope SSRF) |
| IMDSv2 token flow | PUT token → GET with header | Caution |
| Identity proof | `get-caller-identity`/`tokeninfo` once | Yes (read-only) |
| Key validation | single whoami call | Yes |
| Resource enumeration / changes | list buckets, spin instances, edit IAM | **No — never** |
| Privilege escalation in the account | — | **No** (report as lead) |

## Bypass ladder (one variable at a time)
1. Reach: direct metadata IP → DNS rebind → alternate representations (per [[ssrf]]).
2. Version: IMDSv1 direct → IMDSv2 token dance.
3. Provider: AWS ↔ GCP ↔ Azure metadata shapes + required headers.
4. Credential use: identity proof only — never beyond.

## Evidence to capture
- The SSRF request reaching metadata + the (redacted) credential/identity response, or
  the single identity call proving a leaked key is live.
- The role/permissions scope described from the identity response (do not act on it).

## False-positive traps
- Metadata endpoint reachable but returning no credentials (no role attached).
- A key that is already expired/revoked.
- IMDSv2 enforced so IMDSv1 fetch fails (good posture).
- A "metadata" response that is the app's own 404.

## Stop conditions
Stop at credential retrieval or identity proof. **Never** enumerate or modify cloud
resources, escalate, or persist. Report escalation potential as a lead, unexecuted.

## Chain opportunities
SSRF → metadata → IAM creds → (described, not executed) account access; leaked key →
identity → report. See [[ssrf]], [[cloud-storage]], [[deserialization]].

## References
- OWASP WSTG cloud testing; AWS/GCP/Azure metadata & IAM hardening docs.
- MITRE CWE-918 (SSRF) and CWE-269 (Improper Privilege Management).
- Cloud providers' IMDSv2 guidance (paraphrased).

## Related skills
- [[ssrf]]
- [[cloud-storage]]
