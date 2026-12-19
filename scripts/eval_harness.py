#!/usr/bin/env python3
"""eval_harness.py — offline evaluation harness for hunting skills (Phase 3).

What this IS:
  A deterministic, OFFLINE check of the orchestrator's *decision logic* against
  golden fixtures: does the right skill resolve, does the detector + FP gate
  classify a captured vulnerable/safe fixture correctly, and does a "confirmed"
  verdict carry a complete evidence bundle shape (evidence-packaging contract).

What this is NOT:
  It does not send traffic, launch labs, or auto-exploit anything. Fixtures are
  static request/response captures from self-hosted OSS labs (Juice Shop /
  WebGoat / DVWA / crAPI / VAmPI). No network is used, in CI or otherwise.

Golden case files live in evals/cases/<skill>.yaml; fixtures in
evals/fixtures/<name>/ (request.http, response.http, signal.json, and —
for confirmed cases — baseline.http).

Subcommands:
  run      evaluate all cases, print metrics, exit nonzero on regression/FP
  report   same as run, but also (re)write evals/REPORT.md
  list     list discovered cases

Exit codes: 0 all green, 1 regression or false positive, 2 usage/structure,
3 missing fixture/file.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts import skill_registry as sr  # noqa: E402

EVALS = ROOT / "evals"
CASES_DIR = EVALS / "cases"
FIXTURES_DIR = EVALS / "fixtures"
REPORT_PATH = EVALS / "REPORT.md"

VALID_EXPECTED = {"confirmed", "lead", "none"}
VALID_KIND = {"vulnerable", "safe"}
# Confirmed verdicts must ship these files (evidence-packaging contract).
EVIDENCE_FILES = ("baseline.http", "request.http", "response.http", "signal.json")


# ---------------------------------------------------------------------------
# Golden cases are YAML. PyYAML is the one third-party dependency (see
# requirements.txt); it is a tiny, ubiquitous, offline-installable package.
# We never hand-roll a YAML parser — that is a reliability trap.
# ---------------------------------------------------------------------------
def load_yaml(text: str) -> dict:
    try:
        import yaml  # type: ignore
    except ImportError as exc:  # pragma: no cover - environment guard
        raise SystemExit(
            "eval_harness requires PyYAML (pip install -r requirements.txt)"
        ) from exc
    return yaml.safe_load(text)


# ---------------------------------------------------------------------------
# Model
# ---------------------------------------------------------------------------
@dataclass
class CaseResult:
    case_id: str
    skill: str
    kind: str
    expected: str
    verdict: str
    passed: bool
    steps: int
    max_steps: int
    notes: list[str] = field(default_factory=list)


def _fixture_dir(name: str) -> Path:
    return FIXTURES_DIR / name


def _read(path: Path) -> str:
    if not path.exists():
        raise FileNotFoundError(str(path))
    return path.read_text(encoding="utf-8")


def _eval_condition(cond: dict, signal: dict, response: str) -> bool:
    """A single leaf condition: {signal: key} or {response_contains: text}."""
    if "signal" in cond:
        return bool(signal.get(cond["signal"]))
    if "response_contains" in cond:
        return cond["response_contains"] in response
    if "response_not_contains" in cond:
        return cond["response_not_contains"] not in response
    raise ValueError(f"unknown condition: {cond}")


def _eval_group(group: dict, signal: dict, response: str) -> bool:
    """A group is {all: [...]} or {any: [...]} of leaf conditions."""
    if not group:
        return False
    if "all" in group:
        return all(_eval_condition(c, signal, response) for c in group["all"])
    if "any" in group:
        return any(_eval_condition(c, signal, response) for c in group["any"])
    # bare single condition
    return _eval_condition(group, signal, response)


def classify(detector: dict, signal: dict, response: str) -> str:
    """Deterministic verdict: confirmed > lead > none."""
    confirmed = detector.get("confirmed_when")
    lead = detector.get("lead_when")
    if confirmed and _eval_group(confirmed, signal, response):
        return "confirmed"
    if lead and _eval_group(lead, signal, response):
        return "lead"
    return "none"


def evaluate_case(skill: str, detector: dict, case: dict, registry: dict) -> CaseResult:
    cid = case["id"]
    kind = case["kind"]
    expected = case["expected"]
    max_steps = int(case.get("max_steps", 0))
    notes: list[str] = []

    if kind not in VALID_KIND:
        raise ValueError(f"{cid}: bad kind {kind!r}")
    if expected not in VALID_EXPECTED:
        raise ValueError(f"{cid}: bad expected {expected!r}")

    # 1) Skill resolution: the named skill must resolve via the registry.
    resolved = sr.resolve(registry, skill)
    if skill not in resolved:
        notes.append(f"skill {skill!r} does not resolve via registry")

    fx = _fixture_dir(case["fixture"])
    signal = json.loads(_read(fx / "signal.json"))
    response = _read(fx / "response.http")
    steps = int(signal.get("steps", max_steps))

    # 2) Classify with the detector + FP gate.
    verdict = classify(detector, signal, response)

    # 3) Evidence-shape gate: a confirmed verdict must carry a full bundle.
    if verdict == "confirmed":
        missing = [f for f in EVIDENCE_FILES if not (fx / f).exists()]
        if missing:
            notes.append(f"confirmed but missing evidence files: {missing}")
            verdict = "lead"  # cannot claim confirmed without the bundle
        if not signal.get("owned_account", False):
            notes.append("confirmed but fixture not marked owned_account")
            verdict = "lead"

    # 4) Bounded time-to-proof.
    if verdict == "confirmed" and max_steps and steps > max_steps:
        notes.append(f"exceeded max_steps ({steps} > {max_steps})")

    passed = (verdict == expected) and not notes
    return CaseResult(cid, skill, kind, expected, verdict, passed, steps, max_steps, notes)


def discover_cases() -> list[Path]:
    if not CASES_DIR.exists():
        return []
    return sorted(CASES_DIR.glob("*.yaml"))


def run_all(registry: dict) -> list[CaseResult]:
    results: list[CaseResult] = []
    for cf in discover_cases():
        doc = load_yaml(_read(cf))
        skill = doc["skill"]
        detector = doc.get("detector", {})
        for case in doc["cases"]:
            results.append(evaluate_case(skill, detector, case, registry))
    return results


# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------
def compute_metrics(results: list[CaseResult], registry: dict) -> dict:
    tp = fp = fn = tn = 0
    for r in results:
        positive = r.verdict in ("confirmed", "lead")
        should_be_positive = r.kind == "vulnerable"
        if should_be_positive and positive:
            tp += 1
        elif should_be_positive and not positive:
            fn += 1
        elif not should_be_positive and positive:
            fp += 1
        else:
            tn += 1

    controls = [r for r in results if r.kind == "safe"]
    control_fp = [r for r in controls if r.verdict != "none"]
    fp_rate = (len(control_fp) / len(controls)) if controls else 0.0

    precision = tp / (tp + fp) if (tp + fp) else 1.0
    recall = tp / (tp + fn) if (tp + fn) else 1.0

    covered = {r.skill for r in results}
    total_skills = len(registry["skills"])
    coverage = len(covered) / total_skills if total_skills else 0.0

    regressions = [r for r in results if not r.passed]
    return {
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "precision": precision, "recall": recall,
        "fp_rate": fp_rate,
        "fp_controls": [r.case_id for r in control_fp],
        "coverage": coverage,
        "covered_skills": sorted(covered),
        "total_skills": total_skills,
        "regressions": [r.case_id for r in regressions],
        "num_cases": len(results),
    }


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------
def render_report(results: list[CaseResult], metrics: dict) -> str:
    lines = [
        "# Evaluation Report",
        "",
        "> Generated by `scripts/eval_harness.py`. OFFLINE decision-logic eval",
        "> over static lab fixtures — no traffic is sent to any host.",
        "",
        "## Summary",
        "",
        f"- Cases: **{metrics['num_cases']}**",
        f"- Precision: **{metrics['precision']:.2f}**  |  Recall: **{metrics['recall']:.2f}**",
        f"- False-positive rate on controls: **{metrics['fp_rate']:.2f}** "
        + ("✅" if metrics["fp_rate"] == 0 else "❌"),
        f"- Skill coverage: **{len(metrics['covered_skills'])}/{metrics['total_skills']}** "
        f"({metrics['coverage'] * 100:.0f}%)",
        f"- Regressions: **{len(metrics['regressions'])}** "
        + ("✅" if not metrics["regressions"] else f"❌ {metrics['regressions']}"),
        "",
        "## Per-case results",
        "",
        "| Case | Skill | Kind | Expected | Verdict | Steps | Result |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in sorted(results, key=lambda x: x.case_id):
        bound = f"{r.steps}/{r.max_steps}" if r.max_steps else str(r.steps)
        mark = "✅ pass" if r.passed else "❌ FAIL"
        lines.append(
            f"| {r.case_id} | {r.skill} | {r.kind} | {r.expected} | "
            f"{r.verdict} | {bound} | {mark} |"
        )
        for n in r.notes:
            lines.append(f"| | | | | | | ⚠ {n} |")

    lines += [
        "",
        "## Covered skills",
        "",
        ", ".join(f"`{s}`" for s in metrics["covered_skills"]) or "_none_",
        "",
        "## Known gaps",
        "",
        f"- {metrics['total_skills'] - len(metrics['covered_skills'])} skills "
        "have no fixture yet (MVP covers 5 classes; expand per release).",
        "- Fixtures exercise decision logic only; live-lab validation is a "
        "separate, explicitly-invoked docker-compose step (never in CI).",
        "",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def _print_summary(metrics: dict) -> None:
    print(f"cases: {metrics['num_cases']}  "
          f"precision: {metrics['precision']:.2f}  "
          f"recall: {metrics['recall']:.2f}  "
          f"fp_rate: {metrics['fp_rate']:.2f}  "
          f"coverage: {len(metrics['covered_skills'])}/{metrics['total_skills']}")
    if metrics["fp_controls"]:
        print(f"FALSE POSITIVES on controls: {metrics['fp_controls']}")
    if metrics["regressions"]:
        print(f"REGRESSIONS: {metrics['regressions']}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Offline skill evaluation harness")
    ap.add_argument("command", choices=["run", "report", "list"], nargs="?", default="run")
    args = ap.parse_args(argv)

    registry = sr._load_registry()

    if args.command == "list":
        for cf in discover_cases():
            doc = load_yaml(_read(cf))
            ids = ", ".join(c["id"] for c in doc["cases"])
            print(f"{doc['skill']}: {ids}")
        return 0

    try:
        results = run_all(registry)
    except FileNotFoundError as exc:
        print(f"missing fixture file: {exc}", file=sys.stderr)
        return 3

    metrics = compute_metrics(results, registry)
    _print_summary(metrics)

    if args.command == "report":
        REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
        REPORT_PATH.write_text(render_report(results, metrics), encoding="utf-8")
        print(f"wrote {REPORT_PATH.relative_to(ROOT)}")

    # Regression or any control false-positive fails the run (CI gate).
    if metrics["regressions"] or metrics["fp_rate"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
