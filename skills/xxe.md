---
id: xxe
name: XML External Entity
phase: exploit
severity: high
aliases: [xxe, xml-external-entity, xxe-injection]
tags: [injection, parser, xml, file-read, server-side, oob]
---

# XML External Entity (XXE)

## When to use / when not to
Use when the app parses attacker-controlled XML: SOAP/XML APIs, SAML, SVG/DOCX/XLSX
uploads, RSS/sitemap import, SSO metadata, `Content-Type: application/xml` or
`text/xml` bodies, and any endpoint that accepts `.xml`. **Do not** use on
endpoints that only echo XML back to the client (no server-side parse) or where a
hardened parser with entities disabled is already proven.

## Attack model
- **Asset:** server filesystem, internal services, parser host.
- **Authority decision:** does the XML parser resolve external/general entities and
  DTDs on untrusted input?
- **Attacker input:** the XML body, a `DOCTYPE`, and entity definitions.
- **Expected proof:** server-side file content returned in the response (in-band),
  or an authenticated callback to your own Collaborator host (out-of-band/blind).

## Quick checks (safe, read-only first)
1. Send a benign well-formed doc; capture the baseline parse response.
2. Add a harmless internal entity (`<!ENTITY x "test">`, reference `&x;`) and see
   if it expands in the response — proves entity processing without touching files.
3. Probe a non-existent `SYSTEM` id and compare the error (DTD/entity errors reveal
   a resolving parser).
4. Only after that, try a low-sensitivity file read (`/etc/hostname`) or an OOB DNS
   ping to your marker subdomain.

## Payload / variant families
| Family | Example (abbreviated) | Safe? |
|---|---|---|
| Internal entity echo | `<!DOCTYPE r [<!ENTITY x "PROBE">]><r>&x;</r>` | Yes (no I/O) |
| Classic file read | `<!ENTITY xxe SYSTEM "file:///etc/hostname">` | Yes (low-sensitivity file only) |
| PHP wrapper read | `php://filter/convert.base64-encode/resource=index.php` | Caution (source disclosure) |
| OOB / blind (param entity) | external DTD on your Collaborator that exfils via a marker URL | Yes (marker only) |
| SSRF via XXE | `SYSTEM "http://169.254.169.254/..."` (cloud metadata) | Caution (in-scope only) |
| Billion-laughs / DoS | nested entity expansion | **No — never** (DoS) |

## Bypass ladder (one variable at a time)
1. Entity type: general → parameter entity (`%`) when the response is blind.
2. Transport: in-band reflection → OOB external DTD fetch.
3. Scheme: `file://` → `http://` → `php://filter` → `jar:`/`netdoc:` per stack.
4. Content-type: `application/xml` → `text/xml` → force XML on a JSON endpoint.
5. Vector: raw body → SVG/`.docx`/`.xlsx` upload → SAML `Response`.

## Evidence to capture
- Baseline (benign XML) request/response.
- Modified request with the entity payload + the response showing file content, or
  the timestamped Collaborator hit with the unique per-target marker.
- Parser/stack identification; account/role context; exact endpoint + method.
- For OOB: the marker string tying the callback to this target/param.

## False-positive traps
- The payload is reflected as text but never parsed (client-side only).
- Error mentions "DOCTYPE" but entities are actually disabled (no expansion).
- A WAF fetches your Collaborator URL, not the target (verify the source IP/UA).
- Callback caused by your own `curl`/browser — never open the Collaborator yourself.

## Stop conditions
Stop once one file read or one authenticated OOB callback is proven. Do not chase
large file exfil, do not trigger expansion/DoS, and stop if the parser is confirmed
hardened (entities disabled) after the entity-type + transport families are exhausted.

## Chain opportunities
XXE → local file read (secrets/config) → credential reuse; XXE → SSRF → cloud
metadata → IAM creds; XXE in SAML → authentication bypass. See [[ssrf]], [[saml]],
[[lfi]], [[file-upload]].

## References
- OWASP WSTG "Testing for XML Injection"; OWASP XXE Prevention Cheat Sheet (CC BY-SA).
- PortSwigger Web Security Academy — XXE (summary + link only).
- MITRE CWE-611 (Improper Restriction of XML External Entity Reference).
- PayloadsAllTheThings — XXE Injection (MIT, keep notice).

## Related skills
- [[ssrf]]
- [[lfi]]
- [[file-upload]]
- [[saml]]
