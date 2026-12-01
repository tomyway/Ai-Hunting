---
id: deserialization
name: Insecure Deserialization
phase: exploit
severity: critical
aliases: [deserialization, insecure-deserialization, object-injection]
tags: [injection, deserialization, rce, parser, server-side]
---

# Insecure Deserialization

## When to use / when not to
Use when the app deserializes attacker-controlled data: serialized cookies/tokens,
`view-state`, cache/session blobs, message-queue payloads, and bodies for Java
(`rO0`), .NET (`AAEAAAD`), Python pickle, PHP `O:`/`a:`, Ruby/YAML, or Node
(`node-serialize`). **Do not** use where only signed+verified or schema-validated
formats (plain JSON to a typed struct) are accepted.

## Attack model
- **Asset:** the application process (deserialization → gadget → code execution).
- **Authority decision:** does the app deserialize untrusted bytes into live objects
  without integrity checks or type allow-lists?
- **Attacker input:** a crafted serialized object / gadget chain.
- **Expected proof:** a controlled, **non-destructive** server-side effect — an OOB
  callback with a unique marker, or a benign timing/echo — demonstrating object
  instantiation. Do not drop shells.

## Quick checks (safe, read-only first)
1. Identify the format by magic bytes/prefix (`rO0`=Java b64, `AAEAAAD`=.NET,
   `O:`/`a:`=PHP, `{`/YAML tags, pickle opcodes).
2. Corrupt one byte and compare the error — deserialization stack traces confirm the sink.
3. Flip a boolean/role field in a readable serialized object and observe server effect.
4. Only then build a **benign** gadget that performs a DNS/HTTP callback to your
   marker (no command execution, no file writes).

## Payload / variant families
| Family | Example | Safe? |
|---|---|---|
| Format fingerprint | magic-byte / error diffing | Yes |
| Field tamper | flip `isAdmin`/`role` in PHP `O:`/JSON | Yes (own object) |
| OOB gadget (benign) | ysoserial `URLDNS` (Java) → DNS callback | Yes (marker, no exec) |
| Property-oriented (POP) | PHP magic-method chain to a benign sink | Caution |
| RCE gadget (`CommandCollection`, reverse shell) | — | **No — never** |
| DoS gadgets | — | **No — never** |

## Bypass ladder (one variable at a time)
1. Format: try the stack's native serializer first, then alternates it accepts.
2. Integrity: if signed, test key confusion / unsigned-accepted / stripped MAC.
3. Gadget intent: detection-only (`URLDNS`-style OOB) before any POP chain.
4. Encoding/transport: base64 ↔ raw, cookie ↔ body ↔ header.
5. Oracle: error diff → field-tamper effect → OOB callback.

## Evidence to capture
- The original serialized blob and your modified version (diff).
- The server effect: timestamped OOB hit with per-target marker, or the field-tamper
  state change (before/after), or the deserialization stack trace.
- Format/library+version; endpoint; account/role.

## False-positive traps
- Base64 that is plain JSON/text, never deserialized into objects.
- A stack trace from input validation, not object instantiation.
- Your own tooling causing the OOB callback.
- Signed tokens where tampering is correctly rejected (no finding).

## Stop conditions
Stop at a benign OOB callback or a field-tamper authority change. **Never** run RCE,
file-write, or DoS gadgets, and never pivot into the host. Exhaust format + integrity
+ detection-gadget families, then mark tested.

## Chain opportunities
Deserialization → RCE (report as lead with the benign OOB proof; do not weaponize) →
host/secret compromise; field-tamper → privilege escalation / auth bypass. See
[[command-injection]], [[jwt]], [[auth-bypass]].

## References
- OWASP WSTG "Testing for Object Deserialization"; OWASP Deserialization Cheat Sheet (CC BY-SA).
- PortSwigger Web Security Academy — Insecure deserialization (summary + link only).
- MITRE CWE-502 (Deserialization of Untrusted Data).
- ysoserial / PayloadsAllTheThings references (respect project licences; detection gadgets only).

## Related skills
- [[command-injection]]
- [[jwt]]
- [[auth-bypass]]
