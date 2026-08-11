"""Core types for step-failure-audit."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

SEVERITY_ORDER = ["info", "warning", "error", "critical"]


@dataclass
class Step:
    """One step in an agent trajectory (plan / tool / observation / llm / answer)."""

    step: str
    kind: str  # plan, tool, observation, llm, answer
    status: str = "ok"  # ok, error, warning, skipped
    detail: str = ""
    latency_ms: float = 0.0
    attributes: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "step": self.step,
            "kind": self.kind,
            "status": self.status,
            "detail": self.detail,
            "latency_ms": self.latency_ms,
            "attributes": self.attributes,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Step:
        return cls(
            step=str(d.get("step", "")),
            kind=str(d.get("kind", "llm")),
            status=str(d.get("status", "ok")),
            detail=str(d.get("detail", "")),
            latency_ms=float(d.get("latency_ms", 0)),
            attributes=dict(d.get("attributes", {})),
        )


@dataclass
class Trajectory:
    """A full agent run: ordered steps + final answer."""

    run_id: str
    steps: list[Step] = field(default_factory=list)
    answer: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def final_answer(self) -> str:
        if self.answer:
            return self.answer
        # Fallback: last llm/answer step detail
        for s in reversed(self.steps):
            if s.kind in ("answer", "llm"):
                return s.detail
        return ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "steps": [s.to_dict() for s in self.steps],
            "answer": self.answer,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Trajectory:
        return cls(
            run_id=str(d.get("run_id", d.get("id", "unknown"))),
            steps=[Step.from_dict(s) for s in d.get("steps", [])],
            answer=str(d.get("answer", "")),
            metadata=dict(d.get("metadata", {})),
        )


@dataclass
class Finding:
    """A single audit finding."""

    check: str
    severity: str  # info / warning / error / critical
    message: str
    run_id: str = ""
    step: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "check": self.check,
            "severity": self.severity,
            "message": self.message,
            "run_id": self.run_id,
            "step": self.step,
        }


@dataclass
class AuditReport:
    """Aggregate audit report over a set of trajectories."""

    runs_audited: int
    findings: list[Finding] = field(default_factory=list)
    runs_flagged: int = 0

    @property
    def error_count(self) -> int:
        return sum(1 for f in self.findings if f.severity in ("error", "critical"))

    @property
    def warning_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == "warning")

    def summary(self) -> dict[str, Any]:
        return {
            "runs_audited": self.runs_audited,
            "runs_flagged": self.runs_flagged,
            "findings": len(self.findings),
            "errors": self.error_count,
            "warnings": self.warning_count,
        }
