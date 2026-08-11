"""Trajectory loader — reads JSONL run files (one trajectory per line)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

from .types import Trajectory


def load_trajectories(path: str | Path) -> list[Trajectory]:
    """Load trajectories from a JSONL file. Skips malformed lines with a warning."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"trajectory file not found: {p}")

    trajectories: list[Trajectory] = []
    with open(p, encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
                trajectories.append(Trajectory.from_dict(d))
            except (json.JSONDecodeError, TypeError) as e:
                print(f"warning: skipping malformed line {lineno}: {e}")
    return trajectories


def load_trajectories_iter(path: str | Path) -> Iterable[Trajectory]:
    """Lazy loader for large files."""
    p = Path(path)
    with open(p, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                yield Trajectory.from_dict(json.loads(line))
            except (json.JSONDecodeError, TypeError):
                continue
