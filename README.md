# 🔍 step-failure-audit

[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![CI](https://github.com/wwb-bill/step-failure-audit/actions/workflows/ci.yml/badge.svg)](https://github.com/wwb-bill/step-failure-audit/actions/workflows/ci.yml)
[![No Dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen)](#)

**Detect hidden intermediate-step failures in agent trajectories.**

Agent runs often *look* correct: the final answer is confident and well-formed, while an earlier tool call silently failed, a step was skipped after an error, or the answer was never grounded in observed content. step-failure-audit audits the full **plan → tool → observation → answer** chain and surfaces those hidden failures — the failure mode behind "correct-looking-but-broken" agent runs.

Complements [agent-trace](https://github.com/wwb-bill/agent-trace) (captures spans) — step-failure-audit *analyzes* the captured trajectory.

> Zero dependencies. Pure Python stdlib.

## Quick Start

```bash
pip install step-failure-audit
```

## Usage

```bash
step-failure-audit audit runs.jsonl
step-failure-audit audit runs.jsonl --json
step-failure-audit audit runs.jsonl --fail-on error   # CI gate
step-failure-audit checks                              # list checks
```

## Trajectory format

JSONL — one run per line:

```json
{"run_id": "r1", "steps": [
  {"step": "plan", "kind": "plan", "status": "ok", "detail": "Search then summarize"},
  {"step": "search", "kind": "tool", "status": "error", "detail": "connection timeout"},
  {"step": "answer", "kind": "llm", "status": "ok", "detail": "The answer is 42."}
], "answer": "The answer is 42."}
```

## Checks

| Check | Severity | Detects |
|-------|:--:|---------|
| `plan-exists` | error/warning | Trajectory missing a plan step, or empty run |
| `hidden-tool-error` | **error** | Tool failed but final answer doesn't mention it |
| `stalled-step` | warning | Step latency ≥ threshold (retry loops, hangs) |
| `empty-intermediate` | warning | Step reported ok but produced no output |
| `answer-grounding` | warning | Answer terms absent from observations (hallucination risk) |
| `skip-after-error` | warning | Step skipped immediately after an error (masked failure) |

## API

```python
from step_failure_audit import AuditEngine, load_trajectories

engine = AuditEngine()
report = engine.audit(load_trajectories("runs.jsonl"))
for finding in report.findings:
    print(f"[{finding.severity}] {finding.check}: {finding.message}")
```

## License

MIT © [wwb-bill](https://github.com/wwb-bill)
