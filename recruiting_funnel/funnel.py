"""Stage-by-stage conversion math for the recruiting funnel."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Iterable

from .ingest import Candidate
from .stages import STAGES, stage_rank


@dataclass(frozen=True)
class StageStats:
    stage: str
    reached: int
    advanced: int  # how many made it past this stage

    @property
    def pass_rate(self) -> float:
        if self.reached == 0:
            return 0.0
        return self.advanced / self.reached

    @property
    def drop_rate(self) -> float:
        return 1.0 - self.pass_rate


def _reached_counts(candidates: Iterable[Candidate]) -> Counter:
    """Count, for each stage, how many candidates reached at least that stage."""
    counts: Counter = Counter()
    for c in candidates:
        furthest = stage_rank(c.furthest_stage)
        for i, stage in enumerate(STAGES):
            if i <= furthest:
                counts[stage] += 1
    return counts


def compute_funnel(candidates: Iterable[Candidate]) -> list[StageStats]:
    """Return per-stage stats. The final stage's `advanced` equals its `reached`."""
    candidates = list(candidates)
    reached = _reached_counts(candidates)
    stats: list[StageStats] = []
    for i, stage in enumerate(STAGES):
        n_here = reached[stage]
        n_next = reached[STAGES[i + 1]] if i + 1 < len(STAGES) else n_here
        stats.append(StageStats(stage=stage, reached=n_here, advanced=n_next))
    return stats


def funnel_by_role(candidates: Iterable[Candidate]) -> dict[str, list[StageStats]]:
    grouped: dict[str, list[Candidate]] = {}
    for c in candidates:
        grouped.setdefault(c.role, []).append(c)
    return {role: compute_funnel(group) for role, group in grouped.items()}


def stage_pass_rate(stats: list[StageStats], stage: str) -> float:
    for s in stats:
        if s.stage == stage:
            return s.pass_rate
    raise ValueError(f"stage {stage!r} not found")
