"""step-failure-audit — detect hidden intermediate-step failures in agent trajectories.

Trajectories often look correct: the final answer is confident and well-formed,
while an earlier tool call failed, a step was silently skipped, or the answer
was never grounded in observed content. This library audits the full
plan → tool → observation → answer chain and surfaces those hidden failures.

Usage:
    from step_failure_audit import AuditEngine, load_trajectories

    engine = AuditEngine()
    report = engine.audit(load_trajectories("runs.jsonl"))
    for finding in report.findings:
        print(finding.check, finding.severity, finding.message)
"""

from .types import Step, Trajectory, Finding, AuditReport
from .loader import load_trajectories, load_trajectories_iter
from .checks import ALL_CHECKS, run_checks
from .audit import AuditEngine

__version__ = "0.1.0"

__all__ = [
    "Step",
    "Trajectory",
    "Finding",
    "AuditReport",
    "load_trajectories",
    "load_trajectories_iter",
    "ALL_CHECKS",
    "run_checks",
    "AuditEngine",
]
