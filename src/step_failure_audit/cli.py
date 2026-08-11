"""CLI for step-failure-audit."""

from __future__ import annotations

import json
import sys

from .audit import AuditEngine
from .checks import ALL_CHECKS


def _utf8_stdout() -> None:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def main(argv: list[str] | None = None) -> None:
    args = list(argv) if argv is not None else sys.argv[1:]
    if not args or args[0] in ("--help", "-h"):
        print("step-failure-audit — detect hidden intermediate-step failures in agent trajectories")
        print("\nUsage:")
        print("  step-failure-audit audit <runs.jsonl>                 Audit a trajectory file")
        print("  step-failure-audit audit <runs.jsonl> --json          JSON report")
        print("  step-failure-audit audit <runs.jsonl> --fail-on error Exit 1 if findings at severity")
        print("  step-failure-audit checks                             List available checks")
        sys.exit(0)

    if args[0] == "checks":
        for name, check in ALL_CHECKS:
            print(f"  {name:24s} {check.__doc__.strip().splitlines()[0] if check.__doc__ else ''}")
        sys.exit(0)

    if args[0] != "audit" or len(args) < 2:
        print(f"Unknown: {args[0]}", file=sys.stderr)
        sys.exit(1)

    path = args[1]
    json_out = "--json" in args
    fail_on = "error"
    for i, a in enumerate(args):
        if a == "--fail-on" and i + 1 < len(args):
            fail_on = args[i + 1]

    engine = AuditEngine()
    try:
        report = engine.audit_file(path)
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    if json_out:
        print(json.dumps({
            **report.summary(),
            "findings": [f.to_dict() for f in report.findings],
        }, indent=2, ensure_ascii=False))
    else:
        print(f"step-failure-audit — {report.runs_audited} runs, "
              f"{report.runs_flagged} flagged, "
              f"{report.error_count} errors, {report.warning_count} warnings")
        print()
        for f in report.findings:
            icon = "🔴" if f.severity in ("error", "critical") else "🟡"
            print(f"  {icon} [{f.severity.upper()}] {f.check}: {f.message}")
            if f.run_id:
                print(f"       run={f.run_id} step={f.step or '-'}")

    order = ["info", "warning", "error", "critical"]
    max_sev = max((order.index(f.severity) for f in report.findings), default=0)
    sys.exit(1 if max_sev >= order.index(fail_on) else 0)


if __name__ == "__main__":
    _utf8_stdout()
    main()
