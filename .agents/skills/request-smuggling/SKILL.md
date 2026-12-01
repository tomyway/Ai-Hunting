---
id: request-smuggling
name: HTTP Request Smuggling
phase: exploit
severity: high
aliases: [request-smuggling, http-request-smuggling, http-desync, smuggling]
tags: [infrastructure, request-smuggling, desync, edge, server-side]
---

# HTTP Request Smuggling (Desync)

## When to use / when not to
Use when a front-end proxy/CDN forwards to a back-end over keep-alive and the two may
disagree on request boundaries (`Content-Length` vs `Transfer-Encoding`). **Do not**
run smuggling that would poison other users' requests on production — use the
timing-based, self-contained detection method and stop at proof. This is a
high-blast-radius class: extreme care, in-scope only.

## Attack model
- **Asset:** the shared connection between proxy and back-end (other users' requests,
  cache, auth).
- **Authority decision:** do the front-end and back-end parse `CL`/`TE` identically?
- **Attacker input:** ambiguous `Content-Length`/`Transfer-Encoding` headers.
- **Expected proof:** a **timing** differential proving desync (CL.TE/TE.CL/TE.TE),
  without capturing or altering any real user's request.

## Quick checks (safe, read-only first)
1. Use PortSwigger's **timing-based** detection: a crafted CL.TE/TE.CL probe that makes
   the socket hang ~5s only if desync exists — purely a latency oracle, no victim impact.
2. Compare the probe's latency to a normal request (multiple controls).
3. Confirm the direction (CL.TE vs TE.CL) with the matching timing probe.
4. Stop at a reproducible timing signal — do **not** queue a malicious prefix on prod.

## Payload / variant families
| Family | Technique | Safe? |
|---|---|---|
| CL.TE timing probe | ambiguous headers causing back-end wait | Yes (timing only) |
| TE.CL timing probe | reverse direction | Yes (timing only) |
| TE.TE obfuscation | `Transfer-Encoding: chunked` variants (space/case/dup) | Yes (timing only) |
| Header obfuscation | `Transfer-Encoding :chunked`, `\tchunked`, dual CL | Yes (detection) |
| Request queue poisoning / capturing user requests | — | **No — never on prod** |
| Cache/auth hijack via smuggled prefix on shared infra | — | **No** |

## Bypass ladder (one variable at a time)
1. Direction: CL.TE → TE.CL → TE.TE.
2. TE obfuscation: space before colon → tab → duplicate TE → bad chunk size.
3. Line endings: `\r\n` vs bare `\n` handling differences.
4. Stop at the timing oracle — do not escalate to prefix injection against live traffic.

## Evidence to capture
- The timing probe request(s) and the measured latency delta vs controls (table).
- Front-end/back-end stack identification if available; the confirmed desync direction.
- A clear statement that only timing detection was performed (no user requests touched).

## False-positive traps
- Network jitter mistaken for the ~5s hang — require repeatable, control-compared timing.
- A WAF delaying malformed requests unrelated to desync.
- HTTP/2-only endpoints where classic CL/TE desync does not apply (check h2-specific).
- A load balancer that normalizes headers (no disagreement reaches the back-end).

## Stop conditions
Stop at a reproducible timing differential. **Never** perform prefix/queue poisoning,
capture user requests, or hijack sessions on production. If timing is flat across
directions and obfuscations, mark not-vulnerable.

## Chain opportunities
Report the desync as a high-severity lead; exploitation (request hijack, cache poisoning,
auth bypass) is described but **not executed** against live users. See [[cache-poisoning]],
[[host-header-injection]].

## References
- PortSwigger Web Security Academy — HTTP request smuggling (incl. timing-based detection; summary + link only).
- OWASP WSTG "Testing for HTTP Splitting/Smuggling" (CC BY-SA).
- MITRE CWE-444 (Inconsistent Interpretation of HTTP Requests).

## Related skills
- [[cache-poisoning]]
- [[host-header-injection]]
- [[crlf-injection]]
