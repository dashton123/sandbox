"""Command-line entry point: `python -m recruiting_funnel ...`."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .ingest import load_candidates, load_scorecards
from .funnel import compute_funnel
from .leak import diagnose_onsite_to_offer
from .report import format_funnel, format_onsite_leak


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="recruiting_funnel",
        description="Analyze a recruiting funnel: conversion + scorecard patterns.",
    )
    p.add_argument(
        "--candidates",
        required=True,
        type=Path,
        help="Path to candidates CSV/JSON (candidate_id, role, source, furthest_stage, outcome).",
    )
    p.add_argument(
        "--scorecards",
        required=True,
        type=Path,
        help="Path to scorecards CSV/JSON (candidate_id, interviewer, stage, rating, recommendation, feedback).",
    )
    p.add_argument(
        "--mode",
        choices=("funnel", "leak", "all"),
        default="all",
        help="Which report to print (default: all).",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    candidates = load_candidates(args.candidates)
    scorecards = load_scorecards(args.scorecards)

    if args.mode in ("funnel", "all"):
        print(format_funnel(compute_funnel(candidates)))
        print()
    if args.mode in ("leak", "all"):
        report = diagnose_onsite_to_offer(candidates, scorecards)
        print(format_onsite_leak(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
