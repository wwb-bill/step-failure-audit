"""Tests for AuditEngine, loader, and CLI."""

import json
from pathlib import Path

import pytest

from step_failure_audit import AuditEngine, load_trajectories, Trajectory, Step


class TestAuditEngine:
    def test_audit_clean_runs(self):
        trajs = [
            Trajectory(run_id="r1", steps=[
                Step(step="plan", kind="plan"),
                Step(step="lookup", kind="tool", detail="Paris is the capital"),
            ], answer="Paris is the capital."),
        ]
        report = AuditEngine().audit(trajs)
        assert report.runs_audited == 1
        assert report.runs_flagged == 0

    def test_audit_flags_hidden_error(self):
        trajs = [
            Trajectory(run_id="r1", steps=[
                Step(step="plan", kind="plan"),
                Step(step="search", kind="tool", status="error", detail="timeout"),
            ], answer="The answer is 42."),
        ]
        report = AuditEngine().audit(trajs)
        assert report.runs_flagged == 1
        assert report.error_count >= 1

    def test_audit_multiple_runs(self):
        trajs = [
            Trajectory(run_id="clean", steps=[Step(step="plan", kind="plan")], answer="ok"),
            Trajectory(run_id="bad", steps=[Step(step="plan", kind="plan")], answer=""),
        ]
        report = AuditEngine().audit(trajs)
        assert report.runs_audited == 2
        assert report.runs_flagged == 1  # bad has no answer (error)

    def test_summary_shape(self):
        trajs = [Trajectory(run_id="r1", steps=[Step(step="x", kind="tool", status="error", detail="e")])]
        s = AuditEngine().audit(trajs).summary()
        assert s["runs_audited"] == 1
        assert "findings" in s and "errors" in s and "warnings" in s


class TestLoader:
    def test_load_jsonl(self, tmp_path: Path):
        p = tmp_path / "runs.jsonl"
        p.write_text("\n".join([
            json.dumps({"run_id": "r1", "steps": [{"step": "plan", "kind": "plan"}], "answer": "a"}),
            json.dumps({"run_id": "r2", "steps": [], "answer": "b"}),
            "not json",
        ]), encoding="utf-8")
        trajs = load_trajectories(p)
        assert len(trajs) == 2
        assert trajs[0].run_id == "r1"
        assert trajs[1].steps == []

    def test_missing_file(self, tmp_path: Path):
        with pytest.raises(FileNotFoundError):
            load_trajectories(tmp_path / "nope.jsonl")

    def test_roundtrip_serialization(self, tmp_path: Path):
        p = tmp_path / "r.jsonl"
        t = Trajectory(run_id="rx", steps=[Step(step="plan", kind="plan", detail="d")], answer="ans")
        p.write_text(json.dumps(t.to_dict()), encoding="utf-8")
        loaded = load_trajectories(p)[0]
        assert loaded.run_id == "rx"
        assert loaded.steps[0].kind == "plan"
        assert loaded.answer == "ans"


class TestCLI:
    def test_audit_cli_json(self, tmp_path: Path, capsys):
        from step_failure_audit.cli import main
        p = tmp_path / "runs.jsonl"
        p.write_text(json.dumps({
            "run_id": "r1",
            "steps": [{"step": "search", "kind": "tool", "status": "error", "detail": "boom"}],
            "answer": "all good",
        }), encoding="utf-8")
        with pytest.raises(SystemExit) as exc:
            main(["audit", str(p), "--json"])
        assert exc.value.code == 1  # error finding -> exit 1
        out = json.loads(capsys.readouterr().out)
        assert out["runs_audited"] == 1
        assert out["errors"] >= 1

    def test_checks_command(self, capsys):
        from step_failure_audit.cli import main
        with pytest.raises(SystemExit):
            main(["checks"])
        out = capsys.readouterr().out
        assert "plan-exists" in out
        assert "hidden-tool-error" in out
