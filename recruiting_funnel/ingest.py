"""Load candidate stage data and interviewer scorecards from CSV or JSON."""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from .stages import STAGE_INDEX

VALID_OUTCOMES = {"in_progress", "rejected", "withdrew", "hired"}
VALID_RECOMMENDATIONS = {"strong_no", "no", "lean_no", "lean_yes", "yes", "strong_yes"}


@dataclass(frozen=True)
class Candidate:
    candidate_id: str
    role: str
    source: str
    furthest_stage: str
    outcome: str

    def __post_init__(self) -> None:
        if self.furthest_stage not in STAGE_INDEX:
            raise ValueError(
                f"candidate {self.candidate_id}: unknown stage {self.furthest_stage!r}"
            )
        if self.outcome not in VALID_OUTCOMES:
            raise ValueError(
                f"candidate {self.candidate_id}: invalid outcome {self.outcome!r}"
            )


@dataclass(frozen=True)
class Scorecard:
    candidate_id: str
    interviewer: str
    stage: str
    rating: int
    recommendation: str
    feedback: str

    def __post_init__(self) -> None:
        if self.stage not in STAGE_INDEX:
            raise ValueError(f"scorecard for {self.candidate_id}: bad stage {self.stage!r}")
        if not 1 <= self.rating <= 4:
            raise ValueError(
                f"scorecard for {self.candidate_id}: rating must be 1-4, got {self.rating}"
            )
        if self.recommendation not in VALID_RECOMMENDATIONS:
            raise ValueError(
                f"scorecard for {self.candidate_id}: bad recommendation {self.recommendation!r}"
            )

    @property
    def is_negative(self) -> bool:
        return self.recommendation in {"strong_no", "no", "lean_no"}

    @property
    def is_positive(self) -> bool:
        return self.recommendation in {"strong_yes", "yes", "lean_yes"}


def _read_rows(path: Path) -> list[dict]:
    if path.suffix.lower() == ".json":
        with path.open() as f:
            data = json.load(f)
        if not isinstance(data, list):
            raise ValueError(f"{path}: expected top-level JSON array")
        return data
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def load_candidates(path: str | Path) -> list[Candidate]:
    rows = _read_rows(Path(path))
    return [
        Candidate(
            candidate_id=row["candidate_id"],
            role=row["role"],
            source=row.get("source", "unknown"),
            furthest_stage=row["furthest_stage"],
            outcome=row["outcome"],
        )
        for row in rows
    ]


def load_scorecards(path: str | Path) -> list[Scorecard]:
    rows = _read_rows(Path(path))
    return [
        Scorecard(
            candidate_id=row["candidate_id"],
            interviewer=row["interviewer"],
            stage=row["stage"],
            rating=int(row["rating"]),
            recommendation=row["recommendation"],
            feedback=row.get("feedback", "").strip(),
        )
        for row in rows
    ]


def index_scorecards_by_candidate(
    scorecards: Iterable[Scorecard],
) -> dict[str, list[Scorecard]]:
    out: dict[str, list[Scorecard]] = {}
    for sc in scorecards:
        out.setdefault(sc.candidate_id, []).append(sc)
    return out
