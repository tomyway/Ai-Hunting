---
id: postmessage-security
name: postMessage Security
phase: exploit
severity: medium
aliases: [postmessage-security, postmessage, window-messaging]
tags: [client-side, postmessage, javascript, cross-origin, messaging]
---

# postMessage Security

## When to use / when not to
Use when the app uses `window.postMessage` between frames/windows: SSO popups,
payment/embed iframes, widget SDKs, OAuth flows, chat/notification bridges. **Do not**
chase handlers that strictly validate `event.origin` and only process typed, inert data.

## Attack model
- **Asset:** the receiving window's origin (its DOM, actions, tokens).
- **Authority decision:** does the `message` handler check `event.origin` before
  trusting `event.data`, and does the sender restrict `targetOrigin`?
- **Attacker input:** a message from an attacker-controlled window/frame.
- **Expected proof:** an unchecked handler acting on your message (DOM write, token
  send, navigation) or a token leaked to `targetOrigin: "*"`.

## Quick checks (safe, read-only first)
1. Grep JS for `addEventListener("message"` and `postMessage(` — list handlers/senders.
2. For each handler: is there an `event.origin`/`event.source` check? What sink does
   `event.data` reach (innerHTML, eval, auth state, navigation)?
3. For each sender: is `targetOrigin` `"*"` while sending secrets/tokens?
4. From your own page, send a benign marker message and observe the handler’s effect.

## Payload / variant families
| Family | Example | Safe? |
|---|---|---|
| Missing origin check | send `{type:"...",data:"PROBE"}` to target frame | Yes (self) |
| Data→sink | message reaching `innerHTML`/eval (DOM XSS bridge) | Caution (self) |
| Wildcard send leak | observe secret sent with `targetOrigin:"*"` to your frame | Yes (self) |
| Origin check bypass | `evil-target.com`, `target.com.evil`, `null` origin | Yes |
| Spoofed `source` logic | abuse `===` on `event.source` assumptions | Yes |
| Real-user exploitation | — | **No** (self-only PoC) |

## Bypass ladder (one variable at a time)
1. Origin check: none → weak substring/`indexOf` → regex gap (`startsWith`/`endsWith`).
2. Data shape: match the expected `type`/schema to reach the sink.
3. Sink: benign marker → DOM/eval sink → auth/navigation action.
4. Direction: receiver abuse vs sender leak (`targetOrigin:"*"`).

## Evidence to capture
- The handler/sender code (file+line), the message you sent, and the observed effect
  (DOM change, token in your frame, navigation) in your own browser.
- Whether origin validation is absent or bypassable; the leaked data if any (redacted).

## False-positive traps
- A handler that validates origin strictly (no finding).
- `targetOrigin:"*"` carrying only non-sensitive, public data.
- Logging the message without acting on it.
- Same-origin-only messaging with no cross-origin exposure.

## Stop conditions
Stop at one proven unchecked-handler action or one real secret leaked to a wildcard
send (self PoC). Do not target real users. Exhaust origin-check + data-shape + sink
families before concluding safe.

## Chain opportunities
postMessage flaw → DOM XSS → ATO; → OAuth/SSO token theft; → cross-frame CSRF. See
[[dom-xss-sinks]], [[oauth]], [[cors-misconfiguration]], [[account-takeover-chains]].

## References
- OWASP WSTG client-side messaging / HTML5 Web Messaging guidance (CC BY-SA).
- PortSwigger Web Security Academy — DOM-based / web messaging (summary + link only).
- MITRE CWE-345 (Insufficient Verification of Data Authenticity).

## Related skills
- [[dom-xss-sinks]]
- [[oauth]]
- [[cors-misconfiguration]]
