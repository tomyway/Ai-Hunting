# Evaluation harness

Measurable quality for the hunting skills. Without measurement, "reference-grade"
is just a claim — this harness turns it into a number that CI can gate on.

## What it does

`scripts/eval_harness.py` runs an **offline** check of the orchestrator's
*decision logic* against golden fixtures:

1. **Skill resolution** — the case's skill must resolve through `runtime/registry.json`.
2. **Detection + FP gate** — a declarative detector classifies each fixture as
   `confirmed` / `lead` / `none`; a *safe control* that comes back as anything
   but `none` is a false positive and fails the run.
3. **Evidence shape** — a `confirmed` verdict must ship a complete bundle
   (`baseline.http`, `request.http`, `response.http`, `signal.json`) and be on an
   owned account, per the `evidence-packaging` contract. Otherwise it is downgraded
   to `lead`.
4. **Bounded time-to-proof** — `confirmed` must be reached within the case's
   `max_steps`.

It computes precision, recall, false-positive rate, and skill coverage, and
writes `evals/REPORT.md`.

## What it is NOT

It sends **no** traffic, launches **no** labs, and auto-exploits **nothing**.
Fixtures are static request/response captures. No network is used in CI.

## Run it

```bash
pip install -r requirements.txt     # PyYAML, offline-installable
python scripts/eval_harness.py run      # evaluate; nonzero exit on regression/FP
python scripts/eval_harness.py report   # same, and (re)write evals/REPORT.md
python scripts/eval_harness.py list     # list discovered cases
```

CI should run `run` and fail the build on a nonzero exit (a regression or any
control false positive).

## Fixtures come from self-hosted OSS labs only

Captures are produced against locally-run, intentionally-vulnerable apps you
host yourself: OWASP Juice Shop (MIT), WebGoat (Apache-2.0), DVWA (GPL-3.0),
crAPI (Apache-2.0), VAmPI (MIT). **Never** point capture tooling at a
third-party hosted instance or any external host. Live-lab validation (bringing
a lab up via docker-compose and replaying a case against it) is a separate,
explicitly-invoked step and is never part of CI.

## Adding a class

1. Capture a vulnerable case and a safe control from a lab you host.
2. Drop them in `evals/fixtures/<name>_vulnerable/` and `..._safe/`
   (`request.http`, `response.http`, `signal.json`; add `baseline.http` for the
   vulnerable one). Mark `"owned_account": true` in `signal.json`.
3. Add a golden case file `evals/cases/<skill>.yaml` with a `detector` whose
   `confirmed_when` requires a proof marker that the safe control does **not**
   produce (this is what keeps the FP rate at 0).
4. `python scripts/eval_harness.py report` and commit the updated `REPORT.md`.

## MVP scope

The first cut covers 5 classes (xxe, idor, ssrf, sqli, xss). Coverage grows per
release; a skill with no fixture is listed under "Known gaps" in the report, and
a skill that regresses fails CI.
