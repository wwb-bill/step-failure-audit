# 🔍 step-failure-audit

[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

**检测 agent 轨迹中隐藏的中间步骤失败。**

很多 agent 运行"看起来正确":最终回答自信且完整,但中间的 tool 调用静默失败、错误后被跳过的步骤、或回答从未被观测内容支撑。step-failure-audit 审计完整的 **plan → tool → observation → answer** 链,找出这些隐藏失败 — 即"看起来对但实际坏了"的 run。

配套 [agent-trace](https://github.com/wwb-bill/agent-trace)(采集 span)— step-failure-audit 分析采集到的轨迹。零依赖。

```bash
pip install step-failure-audit
step-failure-audit audit runs.jsonl
step-failure-audit audit runs.jsonl --json
step-failure-audit audit runs.jsonl --fail-on error
```

```python
from step_failure_audit import AuditEngine, load_trajectories
engine = AuditEngine()
report = engine.audit(load_trajectories("runs.jsonl"))
```

MIT © [wwb-bill](https://github.com/wwb-bill)
