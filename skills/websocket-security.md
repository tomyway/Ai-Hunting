---
id: websocket-security
name: WebSocket Security
phase: exploit
severity: medium
aliases: [websocket-security, websocket, cswsh]
tags: [infrastructure, websocket, realtime, client-side, server-side]
---

# WebSocket Security

## When to use / when not to
Use on apps with WebSocket channels (`ws://`/`wss://`): chat, live dashboards,
notifications, trading/collab, GraphQL subscriptions. Covers the WS handshake
(Cross-Site WebSocket Hijacking) and message-level authz/injection. **Do not** skip
the origin/authentication review — the handshake is where most WS bugs live.

## Attack model
- **Asset:** the WS channel and the data/actions it carries (per-user, per-tenant).
- **Authority decision:** does the handshake validate `Origin` and bind to the session,
  and does each message re-check authorization?
- **Attacker input:** a cross-site handshake, or crafted WS messages.
- **Expected proof:** CSWSH (attacker page opens an authenticated socket), or a message
  that reaches another user's/tenant's data or an unchecked action.

## Quick checks (safe, read-only first)
1. Inspect the handshake: is auth only via cookies? Is `Origin` validated? Any CSRF
   token on the upgrade?
2. CSWSH probe: from your own page, open a socket to the target and see if it connects
   authenticated (cookies auto-sent) and returns your data.
3. Message authz: replay a message with another owned account's id to test IDOR-over-WS.
4. Message injection: send unexpected types/fields (JSON operator/XSS) to the handler.

## Payload / variant families
| Family | Technique | Safe? |
|---|---|---|
| CSWSH | cross-origin page opens authenticated socket | Yes (own session) |
| Missing origin check | handshake with `Origin: evil.example` | Yes |
| Message IDOR | reference another owned account's object id | Yes (own accts) |
| Message injection | XSS/NoSQL/command payloads into message fields | Caution (per class rules) |
| Missing per-message authz | privileged action over WS without re-check | Yes (own accts) |
| Flooding / DoS | high-rate message spam | **No** (DoS) |

## Bypass ladder (one variable at a time)
1. Handshake auth: cookie-only (CSWSH-prone) → token-in-URL → token-in-message.
2. Origin: strict → missing → weak substring check.
3. Message authz: own object → another owned account → cross-tenant id.
4. Message content: valid → type confusion → injection payload (apply the class's skill).

## Evidence to capture
- The handshake request/response (headers, `Origin`, auth).
- For CSWSH: your attacker page opening the socket and receiving authenticated data.
- For message authz: baseline vs tampered message and the cross-account data/action,
  with 2+ owned accounts.

## False-positive traps
- A socket that connects but returns nothing sensitive without further auth.
- Origin enforced at the handshake (CSWSH not possible).
- Public broadcast data not scoped to a user (intended).
- Your own two sessions confused as cross-user — keep account context explicit.

## Stop conditions
Stop at one proven CSWSH data read or one cross-account message action (own accounts).
Never flood or DoS the channel. Exhaust handshake + origin + message-authz families
before marking safe.

## Chain opportunities
CSWSH → live exfil of a victim's data/tokens → ATO; WS message IDOR → cross-tenant data;
WS message injection → XSS/NoSQLi via the socket. See [[csrf]], [[idor]],
[[tenant-isolation]], [[dom-xss-sinks]].

## References
- OWASP WSTG "Testing WebSockets"; OWASP WebSocket guidance (CC BY-SA).
- PortSwigger Web Security Academy — WebSockets / CSWSH (summary + link only).
- MITRE CWE-1385 (Missing Origin Validation in WebSockets).

## Related skills
- [[idor]]
- [[csrf]]
- [[tenant-isolation]]
