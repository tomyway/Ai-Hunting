---
id: email-injection
name: Email Header / SMTP Injection
phase: exploit
severity: medium
aliases: [email-injection, smtp-injection, email-header-injection]
tags: [injection, email, smtp, headers, workflow]
---

# Email Header / SMTP Injection

## When to use / when not to
Use when user input flows into an outbound email: contact/feedback forms, "invite a
friend", share-by-email, support tickets, and — highest value — password-reset and
account-verification senders where the recipient/subject/headers may be influenced.
**Do not** use where the mailer uses a fixed template with no user-controlled
headers/recipients, once proven.

## Attack model
- **Asset:** the email channel and the trust it carries (reset links, verification).
- **Authority decision:** can attacker input add headers (`Cc`/`Bcc`/`To`), alter the
  subject/body, or redirect where a security email is delivered?
- **Attacker input:** CRLF + email header fields, or a second recipient parameter.
- **Expected proof:** a security email delivered to an attacker-controlled address, or
  an injected header/recipient confirmed in a received message — using **your own**
  mailboxes only.

## Quick checks (safe, read-only first)
1. Baseline: trigger a normal email to your owned inbox; read full headers.
2. CRLF header inject into a name/subject field: `Subject%0d%0aBcc:you2@owned`.
3. Parameter pollution on the recipient: duplicate `email=victim@owned&email=you@owned`.
4. Reset-flow abuse: can you add your address to a reset email's recipients, or set
   the reset link host (see password-reset skill)? Use owned accounts on both sides.

## Payload / variant families
| Family | Example | Safe? |
|---|---|---|
| Header inject (CRLF) | `name=foo%0d%0aBcc:attacker@owned` | Yes (own mailboxes) |
| Added recipient | `%0d%0aCc:attacker@owned` | Yes |
| Param pollution | `email=a@owned&email=b@owned` | Yes |
| Subject/body inject | `%0d%0a%0d%0ainjected body` | Yes |
| Reset-link host control | combine with host-header / reset-token flow | Caution (owned acct) |
| Mass spam / open relay abuse | — | **No — never** |

## Bypass ladder (one variable at a time)
1. Field: name → subject → any reflected header field.
2. Separator: `%0d%0a` → `%0a` → unicode/overlong CRLF variants.
3. Header target: `Bcc` → `Cc` → `To` → `Reply-To` → `From` spoof attempt.
4. Shape: single recipient → duplicate-param pollution → array notation.
5. Chain: plain header inject → redirect a reset/verification email specifically.

## Evidence to capture
- Baseline email headers (owned inbox) vs the received message showing the injected
  header/recipient or redirected delivery.
- The exact payload + field; endpoint/method; both mailboxes are yours (state it).
- For reset/verification abuse: the received security email + its link, redacted.

## False-positive traps
- The mailer encodes/strips CRLF so the payload appears literally in the body.
- A "send me a copy" feature doing exactly what it says (intended).
- Your injected header dropped by the MTA, not the app (check what the app set).
- Confusing a successful HTTP 200 with actual delivery — verify in the inbox.

## Stop conditions
Stop once one injected header/recipient or one redirected security email is proven to
your own mailbox. Never spam third parties, never abuse an open relay, never target
real users' addresses. Exhaust field + separator + target families before marking safe.

## Chain opportunities
Email injection → redirect a password-reset/verification email → account takeover;
→ phishing with the app's trusted From; → internal `Bcc` disclosure. See
[[password-reset]], [[crlf-injection]], [[account-takeover-chains]], [[host-header-injection]].

## References
- OWASP WSTG "Testing for Email Header Injection" / SMTP injection guidance (CC BY-SA).
- MITRE CWE-93 (CRLF) and CWE-93-related mail-header neutralization.
- PayloadsAllTheThings — SMTP / Email injection (MIT, keep notice).
- Public disclosed reset-email redirection reports (paraphrased, impact patterns only).

## Related skills
- [[password-reset]]
- [[crlf-injection]]
- [[account-takeover-chains]]
