---
id: report-writing
name: Report Writing
phase: recon
severity: info
aliases: [report-writing, writeup, disclosure-report]
tags: [reporting, writeup, disclosure, triage]
---

# Report Writing

## When to use / when not to
Use only on explicit user request, for a CONFIRMED/VALIDATED finding, to produce a clear,
triager-ready report. **Do not** auto-write reports, inflate severity, or invent evidence
— notes-first; reporting is gated (AGENTS.md §15, ORCHESTRATION.md §5).

## Attack model
- **Asset:** n/a — output skill.
- **Authority decision:** n/a.
- **Expected proof:** a report that a triager can read, reproduce, and accept, with
  severity justified by demonstrated impact.

## Pre-write gate (must pass first)
1. Finding is CONFIRMED/REPORTABLE and passed the 10-question FP checklist (AGENTS.md §7).
2. Evidence bundle exists ([[evidence-packaging]]) with raw baseline+attack pairs.
3. Severity is justified by demonstrated impact (prioritization.md P1–P4), not vuln class.
4. Scope and authorization are confirmed.

## Report structure (mandatory sections)
| Section | Content |
|---|---|
| Title | concise: vuln + asset + impact |
| Summary | one paragraph: what, where, why it matters |
| Severity | P-level + justification tied to proven impact |
| Steps to reproduce | numbered, minimal, deterministic (owned accounts) |
| Proof / evidence | raw request/response pairs, before/after, redacted |
| Impact | "As an attacker I can ... resulting in ..." + affected assets |
| Affected scope | endpoints/roles/tenants; preconditions |
| Remediation | concrete, specific fix guidance |
| References | CWE/OWASP mapping |

## Quality bar / false-positive traps
- No raw reproducible HTTP proof → it is a lead, not a report.
- Severity inflated from the vuln name alone → downgrade.
- Self-only/ client-only effect presented as impact → not reportable.
- Secrets/PII left unredacted → fix before sending.
- Steps that only work once → not deterministic.

## Stop conditions
Write only what the evidence supports. If any pre-write gate item fails, stop and return
the finding to lead/observation. Never submit on the user's behalf without their instruction.

## Chain opportunities
Consumes [[evidence-packaging]] output and the FP gate; drives the `/report` command and
learning-engine triage feedback (`after_triage`).

## References
- AGENTS.md §7–§10 (FP gate, evidence, exploitability); prioritization.md (P1–P4).
- OWASP WSTG reporting; disclosed-report style guides (paraphrased, cited).
- MITRE CWE/CAPEC for classification.

## Related skills
- [[evidence-packaging]]
- [[master-bugbounty-rules]]
