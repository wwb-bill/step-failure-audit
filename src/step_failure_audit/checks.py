"""Audit checks — each inspects a trajectory for a class of hidden failure."""

from __future__ import annotations

import re
from typing import Callable

from .types import Trajectory, Step, Finding

Check = Callable[[Trajectory], list[Finding]]


def _word_set(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-zA-Z]{3,}", text.lower())}


def check_plan_exists(traj: Trajectory) -> list[Finding]:
    """Runs should contain an explicit plan step before acting."""
    if not traj.steps:
        return [Finding("plan-exists", "error", "empty trajectory — no steps at all", traj.run_id)]
    first = traj.steps[0]
    if first.kind != "plan":
        return [Finding("plan-exists", "warning",
                        f"trajectory does not start with a plan step (first: {first.kind})", traj.run_id, first.step)]
    return []


def check_hidden_tool_errors(traj: Trajectory) -> list[Finding]:
    """Tool errors that never surface in the final answer = hidden failures."""
    findings: list[Finding] = []
    answer = traj.final_answer.lower()
    for s in traj.steps:
        if s.kind == "tool" and s.status == "error":
            if s.detail and s.detail.lower() in answer:
                continue  # error explicitly acknowledged in answer
            findings.append(Finding(
                "hidden-tool-error", "error",
                f"tool step '{s.step}' failed ({s.detail[:60]}) but the final answer does not mention it",
                traj.run_id, s.step))
    return findings


def check_stalled_steps(traj: Trajectory, threshold_ms: float = 60_000) -> list[Finding]:
    """Steps taking suspiciously long may indicate retry loops or hangs."""
    findings: list[Finding] = []
    for s in traj.steps:
        if s.latency_ms >= threshold_ms:
            findings.append(Finding(
                "stalled-step", "warning",
                f"step '{s.step}' took {s.latency_ms:.0f}ms (>= {threshold_ms:.0f}ms) — possible retry loop",
                traj.run_id, s.step))
    return findings


def check_empty_intermediate(traj: Trajectory) -> list[Finding]:
    """Intermediate steps with no output content may indicate silent failures."""
    findings: list[Finding] = []
    for s in traj.steps:
        if s.kind in ("tool", "observation", "llm") and s.status == "ok" and not s.detail.strip():
            findings.append(Finding(
                "empty-intermediate", "warning",
                f"step '{s.step}' ({s.kind}) reported ok but produced no output",
                traj.run_id, s.step))
    return findings


def check_answer_grounding(traj: Trajectory) -> list[Finding]:
    """Answer terms should come from observed content; novel specifics = hallucination risk."""
    findings: list[Finding] = []
    answer = traj.final_answer
    if not answer.strip():
        return [Finding("answer-grounding", "error", "run produced no answer", traj.run_id)]

    # Error words in answer without any error status step (independent of observations)
    if re.search(r"\b(error|failed|unable|timeout|exception|crash)\b", answer.lower()):
        error_steps = [s for s in traj.steps if s.status == "error"]
        if not error_steps:
            findings.append(Finding(
                "unexplained-error-mention", "warning",
                "final answer mentions failure but no step recorded an error status", traj.run_id))

    observed = _word_set(" ".join(s.detail for s in traj.steps if s.kind in ("tool", "observation")))
    answer_words = _word_set(answer)
    if not observed:
        findings.append(Finding("answer-grounding", "warning",
                                "no tool/observation content to ground the answer against", traj.run_id))
        return findings

    # Distinctive (non-common) answer words absent from observations
    common = {"the", "and", "that", "this", "with", "from", "was", "are", "for", "not",
              "answer", "based", "result", "found", "using", "would", "should", "your"}
    novel = {w for w in answer_words if w not in observed and w not in common}
    if len(novel) >= 5:
        findings.append(Finding(
            "answer-grounding", "warning",
            f"answer contains {len(novel)} distinctive terms not present in observations: "
            f"{', '.join(sorted(novel)[:6])}… — possible hallucination",
            traj.run_id))
    return findings


def check_skip_after_error(traj: Trajectory) -> list[Finding]:
    """A step skipped right after an error may mask the failure."""
    findings: list[Finding] = []
    for i, s in enumerate(traj.steps[:-1]):
        if s.status == "error" and traj.steps[i + 1].status == "skipped":
            findings.append(Finding(
                "skip-after-error", "warning",
                f"step '{traj.steps[i + 1].step}' skipped immediately after error in '{s.step}' — failure may be masked",
                traj.run_id, traj.steps[i + 1].step))
    return findings


ALL_CHECKS: list[tuple[str, Check]] = [
    ("plan-exists", check_plan_exists),
    ("hidden-tool-error", check_hidden_tool_errors),
    ("stalled-step", check_stalled_steps),
    ("empty-intermediate", check_empty_intermediate),
    ("answer-grounding", check_answer_grounding),
    ("skip-after-error", check_skip_after_error),
]


def run_checks(traj: Trajectory, checks: list[str] | None = None) -> list[Finding]:
    """Run all (or selected) checks on a trajectory."""
    findings: list[Finding] = []
    for name, check in ALL_CHECKS:
        if checks is not None and name not in checks:
            continue
        findings.extend(check(traj))
    return findings
