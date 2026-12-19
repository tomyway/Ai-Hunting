---
id: dom-xss-sinks
name: DOM XSS Sinks
phase: exploit
severity: high
aliases: [dom-xss-sinks, dom-based-xss, dom-sinks]
tags: [client-side, xss, dom, javascript, sinks]
---

# DOM XSS Sinks

## When to use / when not to
Use when client-side JS passes attacker-controllable sources (`location`, `hash`,
`referrer`, `postMessage`, `document.cookie`, storage) into dangerous sinks
(`innerHTML`, `document.write`, `eval`, `setTimeout(str)`, `src`, framework
`v-html`/`dangerouslySetInnerHTML`). **Do not** confuse with reflected server XSS
(that is [[xss]]) — DOM XSS never requires the payload in the server response.

## Attack model
- **Asset:** the victim's authenticated browser context (session, actions, data).
- **Authority decision:** does untrusted source data flow to an execution sink
  without sanitization/encoding?
- **Attacker input:** a crafted URL fragment/param, `postMessage`, or stored value.
- **Expected proof:** script execution in the page origin from a controllable source,
  shown in your own browser.

## Quick checks (safe, read-only first)
1. Map sources→sinks: search JS for `innerHTML`, `document.write`, `eval`,
   `location`, `.hash`, `postMessage`, framework HTML sinks.
2. Put a benign marker in the source (`#domtest=PROBE`) and trace it in DevTools to a sink.
3. Use a harmless proof payload first (`<img src=x onerror=console.log('DOMXSS_PROBE')>`)
   — console log, not `alert`-spam, and only in your own browser.
4. Hash-based (`#`) payloads never hit the server — ideal for a quiet, self-contained PoC.

## Payload / variant families
| Family | Example (via `#`/param in your browser) | Safe? |
|---|---|---|
| `innerHTML` img onerror | `#x=<img src=x onerror=console.log(1)>` | Yes (self) |
| `javascript:` sink | source → `href`/`src` = `javascript:...` | Yes (self) |
| `eval`/`setTimeout(str)` | source reaches string eval | Caution (self only) |
| Framework HTML sink | `dangerouslySetInnerHTML`/`v-html` fed by source | Yes (self) |
| DOM-clobbering assist | named elements overriding JS lookups | Yes |
| Running against real users | — | **No** (self-only PoC) |

## Bypass ladder (one variable at a time)
1. Source: `location.hash` → `search` → `referrer` → `postMessage` → storage.
2. Sink reach: direct → after a `JSON.parse`/decode → after a framework render.
3. Filter evasion: markup variations, SVG, event handlers, `srcdoc`, encoded entities.
4. Context: HTML → attribute → JS string → URL, break out of each in turn.

## Evidence to capture
- The source→sink chain (file + line from the JS), the triggering URL/message, and a
  screenshot/console proof of execution in your own browser.
- Confirmation it executes in the target origin (not a sandbox).
- Whether it is persistent (stored source) or reflected via URL.

## False-positive traps
- Self-only execution requiring the victim to paste JS (that is self-XSS, not a finding).
- A sink fed only by trusted/static values, not the attacker source.
- Framework auto-escaping that neutralizes the sink.
- Execution in a null-origin sandbox iframe (no access to the real origin).

## Stop conditions
Stop at one proven execution from a realistically deliverable source (URL/postMessage/
stored). Never target real users. Exhaust source + sink-reach + filter families, then
mark the sink safe.

## Chain opportunities
DOM XSS → session/token theft → ATO; → CSRF-token read; → admin-context compromise if
an admin views the stored source. See [[xss]], [[postmessage-security]],
[[prototype-pollution]], [[account-takeover-chains]].

## References
- OWASP WSTG "Testing for DOM-based Cross Site Scripting"; OWASP DOM XSS Prevention (CC BY-SA).
- PortSwigger Web Security Academy — DOM-based XSS (summary + link only).
- MITRE CWE-79 (Improper Neutralization of Input During Web Page Generation).

## Related skills
- [[xss]]
- [[postmessage-security]]
- [[prototype-pollution]]
