---
id: tech-fingerprint
name: Technology Fingerprinting
phase: recon
severity: info
aliases: [tech-fingerprint, fingerprinting, tech-detection]
tags: [discovery, recon, fingerprint, stack, waf]
---

# Technology Fingerprinting

## When to use / when not to
Use at the start of every hunt and at each new host: identify the server, framework,
language, CDN/WAF, and components so skill selection and payloads are tech-aware. **Do
not** skip WAF/CDN detection — the fuzzing gate depends on it (AGENTS.md §9).

## Attack model
- **Asset:** knowledge that steers exploitation (right payloads, right paths, WAF-aware).
- **Authority decision:** n/a — recon feeding exploitation.
- **Attacker input:** a few probe requests (read-only).
- **Expected proof:** n/a; output is an accurate stack profile + WAF/CDN status.

## Quick checks (safe, read-only first)
1. Response headers: `Server`, `X-Powered-By`, `Set-Cookie` names (`JSESSIONID`,
   `PHPSESSID`, `csrftoken`), `Via`, `CF-RAY`, security headers.
2. Error pages / stack traces, default favicons (hash), `/` tech markers.
3. JS frameworks (React/Vue/Angular markers), build tool chunks, meta generator tags.
4. WAF/CDN: benign probe → block-page/headers (Cloudflare/Akamai/Imperva signatures).

## Payload / variant families
| Family | Signal | Safe? |
|---|---|---|
| Header fingerprint | Server/X-Powered-By/cookies | Yes |
| Favicon hash | known-icon → product | Yes |
| Error/trace | framework-specific error format | Yes (benign trigger) |
| JS stack markers | framework globals/chunk names | Yes |
| WAF/CDN detect | one benign malicious-looking probe | Yes (single) |
| Version pinning | component versions for known CVEs (as leads) | Yes |

## Bypass ladder (one variable at a time)
1. Surface: headers → cookies → favicon → body markers → error pages.
2. WAF: passive headers (`CF-RAY`) → one benign probe to read a block page.
3. Depth: product → version → component list (map to known CVE leads only).
4. Cross-check: confirm one signal with a second before relying on it.

## Evidence to capture
- The headers/markers used and the concluded stack + versions.
- WAF/CDN status (for the fuzzing gate) and which product.
- A short "payload implications" note (e.g., Jinja2 → SSTI family).

## False-positive traps
- Spoofed/removed `Server`/`X-Powered-By` headers.
- CDN headers masking the origin stack.
- A reverse proxy's framework mistaken for the app's.
- Version from a CDN-cached asset, not the live app.

## Stop conditions
Recon is bounded: once the stack + WAF status are known, proceed to exploitation with
tech-aware skills. Re-fingerprint only on a new host/pivot.

## Chain opportunities
Fingerprint → tech-aware content discovery + payload families (Jinja2→SSTI, Flask→debug,
Spring→actuator); WAF status gates fuzzing. Feeds [[content-discovery]], [[ssti]],
[[subdomain-takeover]], the fuzzing gate.

## References
- OWASP WSTG "Fingerprint Web Server / Application / Framework" (CC BY-SA).
- Wappalyzer / ProjectDiscovery tooling docs (respect licences).
- MITRE CWE-200-adjacent information exposure via banners.

## Related skills
- [[recon]]
- [[content-discovery]]
- [[ssti]]
