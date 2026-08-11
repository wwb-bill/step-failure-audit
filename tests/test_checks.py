"""Tests for individual audit checks."""

from step_failure_audit import Step, Trajectory
from step_failure_audit.checks import (
    check_plan_exists,
    check_hidden_tool_errors,
    check_stalled_steps,
    check_empty_intermediate,
    check_answer_grounding,
    check_skip_after_error,
    run_checks,
)


def _traj(run_id="r1", steps=None, answer=""):
    return Trajectory(run_id=run_id, steps=steps or [], answer=answer)


class TestPlanExists:
    def test_plan_first_ok(self):
        t = _traj(steps=[Step(step="plan", kind="plan"), Step(step="work", kind="llm")])
        assert check_plan_exists(t) == []

    def test_no_plan_warns(self):
        t = _traj(steps=[Step(step="work", kind="llm")])
        f = check_plan_exists(t)
        assert len(f) == 1
        assert f[0].severity == "warning"
        assert f[0].check == "plan-exists"

    def test_empty_trajectory_errors(self):
        t = _traj()
        f = check_plan_exists(t)
        assert len(f) == 1
        assert f[0].severity == "error"


class TestHiddenToolErrors:
    def test_tool_error_not_in_answer(self):
        t = _traj(
            steps=[Step(step="search", kind="tool", status="error", detail="connection timeout")],
            answer="The answer is 42.")
        f = check_hidden_tool_errors(t)
        assert len(f) == 1
        assert f[0].severity == "error"
        assert "does not mention" in f[0].message

    def test_tool_error_acknowledged(self):
        t = _traj(
            steps=[Step(step="search", kind="tool", status="error", detail="connection timeout")],
            answer="Search failed with connection timeout, so here's a fallback.")
        assert check_hidden_tool_errors(t) == []

    def test_successful_tool_ok(self):
        t = _traj(steps=[Step(step="search", kind="tool", status="ok", detail="found 3 docs")])
        assert check_hidden_tool_errors(t) == []


class TestStalledSteps:
    def test_slow_step_warns(self):
        t = _traj(steps=[Step(step="retry", kind="tool", latency_ms=90_000)])
        f = check_stalled_steps(t)
        assert len(f) == 1
        assert f[0].check == "stalled-step"
        assert f[0].severity == "warning"

    def test_fast_steps_ok(self):
        t = _traj(steps=[Step(step="a", kind="llm", latency_ms=500)])
        assert check_stalled_steps(t) == []

    def test_custom_threshold(self):
        t = _traj(steps=[Step(step="a", kind="llm", latency_ms=2_000)])
        assert len(check_stalled_steps(t, threshold_ms=1_000)) == 1
        assert check_stalled_steps(t, threshold_ms=5_000) == []


class TestEmptyIntermediate:
    def test_empty_ok_step_warns(self):
        t = _traj(steps=[Step(step="calc", kind="tool", status="ok", detail="  ")])
        f = check_empty_intermediate(t)
        assert len(f) == 1
        assert f[0].severity == "warning"

    def test_content_ok(self):
        t = _traj(steps=[Step(step="calc", kind="tool", status="ok", detail="x = 1")])
        assert check_empty_intermediate(t) == []

    def test_error_step_not_flagged(self):
        t = _traj(steps=[Step(step="calc", kind="tool", status="error", detail="")])
        assert check_empty_intermediate(t) == []


class TestAnswerGrounding:
    def test_grounded_answer_ok(self):
        t = _traj(
            steps=[Step(step="lookup", kind="tool", detail="Paris is the capital of France")],
            answer="Paris is the capital of France.")
        assert check_answer_grounding(t) == []

    def test_no_answer_errors(self):
        t = _traj(steps=[Step(step="plan", kind="plan")])
        f = check_answer_grounding(t)
        assert f[0].severity == "error"

    def test_no_observations_warns(self):
        t = _traj(steps=[Step(step="plan", kind="plan")], answer="Paris is the capital.")
        f = check_answer_grounding(t)
        assert any(x.check == "answer-grounding" and x.severity == "warning" for x in f)

    def test_novel_terms_warn(self):
        t = _traj(
            steps=[Step(step="lookup", kind="tool", detail="The population is 2 million")],
            answer="The capital is Paris with a population of 2 million, and the GDP is 800 billion euros per year.")
        f = check_answer_grounding(t)
        assert any(x.check == "answer-grounding" for x in f)

    def test_unexplained_error_mention(self):
        t = _traj(
            steps=[Step(step="plan", kind="plan")],
            answer="The system encountered an error, try again later.")
        f = check_answer_grounding(t)
        assert any(x.check == "unexplained-error-mention" for x in f)


class TestSkipAfterError:
    def test_skip_after_error_warns(self):
        t = _traj(steps=[
            Step(step="fetch", kind="tool", status="error"),
            Step(step="parse", kind="tool", status="skipped"),
        ])
        f = check_skip_after_error(t)
        assert len(f) == 1
        assert f[0].check == "skip-after-error"

    def test_no_skip_ok(self):
        t = _traj(steps=[
            Step(step="fetch", kind="tool", status="error"),
            Step(step="parse", kind="tool", status="ok"),
        ])
        assert check_skip_after_error(t) == []


class TestRunChecks:
    def test_all_checks_run(self):
        t = _traj(steps=[Step(step="tool1", kind="tool", status="error", detail="boom")])
        f = run_checks(t)
        names = {x.check for x in f}
        assert "hidden-tool-error" in names
        assert "plan-exists" in names

    def test_checks_filter(self):
        t = _traj(steps=[Step(step="tool1", kind="tool", status="error", detail="boom")])
        f = run_checks(t, checks=["hidden-tool-error"])
        assert {x.check for x in f} == {"hidden-tool-error"}
