"""Audit engine — runs all checks over a set of trajectories."""

from __future__ import annotations

from .types import Trajectory, Finding, AuditReport
from .checks import run_checks


class AuditEngine:
    """Audit trajectories for hidden step failures."""

    def __init__(self, checks: list[str] | None = None, stalled_threshold_ms: float = 60_000):
        self.checks = checks
        self.stalled_threshold_ms = stalled_threshold_ms

    def audit_trajectory(self, traj: Trajectory) -> list[Finding]:
        return run_checks(traj, self.checks)

    def audit(self, trajectories: list[Trajectory]) -> AuditReport:
        report = AuditReport(runs_audited=len(trajectories))
        flagged_runs: set[str] = set()
        for traj in trajectories:
            findings = self.audit_trajectory(traj)
            report.findings.extend(findings)
            if any(f.severity in ("error", "critical") for f in findings):
                flagged_runs.add(traj.run_id)
        report.runs_flagged = len(flagged_runs)
        return report

    def audit_file(self, path: str) -> AuditReport:
        from .loader import load_trajectories
        return self.audit(load_trajectories(path))
