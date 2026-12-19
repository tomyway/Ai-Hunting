---
id: clickjacking
name: Clickjacking
phase: exploit
severity: low
aliases: [clickjacking, ui-redressing, frame-injection]
tags: [client-side, clickjacking, ui-redress, headers, framing]
---

# Clickjacking

## When to use / when not to
Use on pages with **state-changing** actions reachable in one or few clicks: delete
account, change email, transfer funds, grant OAuth, toggle settings. **Do not** report
framing of pages with no sensitive single-click action, or where a confirmation/CSRF
step defeats the attack — those are informational at best.

## Attack model
- **Asset:** a sensitive one-click action performed under the victim's session.
- **Authority decision:** can the page be framed (no `X-Frame-Options`/CSP
  `frame-ancestors`) so an overlay tricks the victim into clicking it?
- **Attacker input:** an attacker page that frames the target with a decoy overlay.
- **Expected proof:** a framing PoC that lands a real sensitive action (shown on your
  own account), not merely that the page frames.

## Quick checks (safe, read-only first)
1. Read response headers: `X-Frame-Options` and CSP `frame-ancestors`.
2. If both are absent/weak, build a local HTML page with an `<iframe src=target>` and
   confirm it renders framed.
3. Identify a sensitive single-click action on the framed page.
4. Overlay a decoy and confirm (on your own account) the click reaches the action.

## Payload / variant families
| Family | Technique | Safe? |
|---|---|---|
| Framing check | local iframe of the target | Yes |
| Opacity overlay | transparent target over a decoy button | Yes (own account) |
| Drag-and-drop / fill | lure drags data into a framed field | Yes (own account) |
| XFO/CSP gap variants | missing header, `ALLOW-FROM` legacy, CSP typo | Yes |
| Double-framing / sandbox tricks | nested frames to defeat weak busters | Yes |
| Targeting real users | — | **No** (self PoC only) |

## Bypass ladder (one variable at a time)
1. Header state: absent XFO → absent `frame-ancestors` → weak/legacy `ALLOW-FROM`.
2. Frame-buster evasion: `sandbox` iframe, `csp` attribute, double framing.
3. Action reach: single click → drag-fill → sequence with pre-filled values.
4. Delivery: same-tab overlay vs popup-under, matched to the action.

## Evidence to capture
- Response headers proving no framing protection.
- The PoC HTML (static) and a screenshot/video of the decoy landing the action on your
  own account, with the before/after state change.
- The exact sensitive action and its impact.

## False-positive traps
- Reporting "page is frameable" with no sensitive one-click action (informational).
- A confirmation dialog / re-auth / CSRF token that breaks the single-click chain.
- SameSite=Lax/Strict cookies blocking the cross-site action.
- Framing protection present on the sensitive page even if absent elsewhere.

## Stop conditions
Stop once one sensitive action is landed via framing on your own account. Never target
real users. If framing protection is present on the sensitive action, mark safe.

## Chain opportunities
Clickjacking → one-click OAuth grant → account linking/ATO; → email/password change →
ATO; → fund transfer. See [[csrf]], [[oauth]], [[account-takeover-chains]].

## References
- OWASP WSTG "Testing for Clickjacking"; OWASP Clickjacking Defense Cheat Sheet (CC BY-SA).
- PortSwigger Web Security Academy — Clickjacking (summary + link only).
- MITRE CWE-1021 (Improper Restriction of Rendered UI Layers / UI Redressing).

## Related skills
- [[csrf]]
- [[oauth]]
- [[account-takeover-chains]]
