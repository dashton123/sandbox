"""Canonical recruiting pipeline stages, ordered earliest to latest."""

STAGES = (
    "applied",
    "recruiter_screen",
    "phone_screen",
    "technical_screen",
    "onsite",
    "offer",
    "hired",
)

STAGE_INDEX = {name: i for i, name in enumerate(STAGES)}


def stage_rank(stage: str) -> int:
    if stage not in STAGE_INDEX:
        raise ValueError(f"unknown stage: {stage!r}")
    return STAGE_INDEX[stage]


def reached(furthest: str, target: str) -> bool:
    """True if a candidate whose furthest stage is `furthest` reached `target`."""
    return stage_rank(furthest) >= stage_rank(target)
