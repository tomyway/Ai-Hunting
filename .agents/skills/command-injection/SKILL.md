---
id: command-injection
name: OS Command Injection
phase: exploit
severity: critical
aliases: [command-injection, cmdi, os-command-injection]
tags: [injection, rce, command, server-side, shell]
---

# OS Command Injection

## When to use / when not to
Use when user input can reach a shell or process invocation: ping/traceroute/network
tools, file converters, PDF/image processors, archive handlers, git/DNS/whois
wrappers, backup/export features, and any field whose value looks like it is passed
to a CLI. **Do not** use on inputs proven to go through safe argument arrays with no
shell, or where only a sandboxed interpreter runs.

## Attack model
- **Asset:** the application's host OS and its privileges.
- **Authority decision:** is attacker input concatenated into a shell command string?
- **Attacker input:** the parameter plus shell metacharacters / separators.
- **Expected proof:** controlled command output in the response (in-band) or an
  authenticated OOB callback carrying a unique marker (blind).

## Quick checks (safe, read-only first)
1. Baseline the normal function (e.g. ping a legitimate host).
2. Append a **non-destructive** separator + harmless command: `; echo MARKER123`,
   `&& echo MARKER123`, `| echo MARKER123`, backticks, `$(echo MARKER123)`.
3. Time-based oracle when blind: `; sleep 5` vs baseline latency (read-only).
4. OOB when no output: `; nslookup <marker>.<your-collaborator>` — marker only.

## Payload / variant families
| Family | Example | Safe? |
|---|---|---|
| Echo marker | `; echo CMDi_<marker>` / `$(echo ...)` | Yes (no state change) |
| Separators | `;` `&&` `||` `|` `` ` `` `$()` newline `%0a` | Yes |
| Time oracle | `; sleep 5` / `& timeout 5` | Yes (read-only) |
| OOB DNS/HTTP | `; nslookup <marker>.<collab>` | Yes (marker only) |
| Identity probe | `; id` / `; whoami` | Yes (read-only) |
| Destructive (`rm`, `>`, fork bombs, reverse shells) | — | **No — never** |

## Bypass ladder (one variable at a time)
1. Separator family: `;` → `&&`/`||` → `|` → `$()`/backtick → newline (`%0a`).
2. Quoting/context: break out of `'...'`, `"..."`, or no-quote contexts in turn.
3. Filter evasion: whitespace (`${IFS}`, `<`, `%09`), concatenation (`c''md`), case.
4. Encoding: URL/double-URL encode metacharacters; base64 + `|bash` only as a last,
   still non-destructive, echo/sleep check.
5. Oracle: in-band output → time-based → OOB callback.

## Evidence to capture
- Baseline request/response for the legitimate function.
- Injected request showing `MARKER`/`id` output, or the timestamped OOB hit with the
  per-target/param marker.
- Exact command context inferred; user/privilege (`id`) if safely shown; endpoint,
  method, account/role.

## False-positive traps
- Marker reflected as input echo, not command output (check it is not in the request).
- Latency from a slow endpoint mistaken for `sleep` — compare multiple controls.
- WAF/proxy resolving your OOB domain instead of the target host.
- A "pingable host" field that validates and never shells out.

## Stop conditions
Stop at one proven `echo MARKER`/`id` output or one authenticated OOB callback. Never
run destructive, persistence, or interactive-shell payloads; never exfiltrate data.
If separator + context + filter families are exhausted with no oracle, mark tested.

## Chain opportunities
Command injection is usually terminal RCE: host compromise, credential/secret
theft, lateral movement, cloud metadata access. Chain from file upload, SSTI, and
deserialization sinks. See [[ssti]], [[deserialization]], [[file-upload]], [[ssrf]].

## References
- OWASP WSTG "Testing for Command Injection"; OWASP Command Injection Defense Cheat Sheet (CC BY-SA).
- PortSwigger Web Security Academy — OS command injection (summary + link only).
- MITRE CWE-78 (Improper Neutralization of Special Elements used in an OS Command).
- PayloadsAllTheThings — Command Injection (MIT, keep notice).

## Related skills
- [[ssti]]
- [[deserialization]]
- [[file-upload]]
- [[ssrf]]
