"""Targeted diagnostic for the onsite-to-offer leak.

This is the conversion step that most often hides the real bottleneck: lots of
candidates make it through screens, then quietly stall at onsite. This module
produces a focused report that surfaces:

  * The onsite -> offer pass rate, overall and per role.
  * Per-interviewer rejection rates at onsite (calibration outliers).
  * Themes from negative onsite scorecards.
  * Onsite candidates with mixed signals (some yes, some no) — the highest-value
    review queue, since those are where one strong veto kills an otherwise
    viable offer.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field

from .funnel import compute_funnel, funnel_by_role, stage_pass_rate
from .ingest import Candidate, Scorecard, index_scorecards_by_candidate
from .patterns import FeedbackTheme, mine_feedback_patterns, emergent_terms


@dataclass
class InterviewerStats:
    name: str
    onsite_interviews: int = 0
    negative_recommendations: int = 0

    @property
    def negative_rate(self) -> float:
        if self.onsite_interviews == 0:
            return 0.0
        return self.negative_recommendations / self.onsite_interviews


@dataclass
class MixedSignalCandidate:
    candidate_id: str
    role: str
    positives: int
    negatives: int
    got_offer: bool
    veto_quotes: list[str] = field(default_factory=list)


@dataclass
class OnsiteLeakReport:
    overall_pass_rate: float
    per_role_pass_rate: dict[str, float]
    interviewer_stats: list[InterviewerStats]
    onsite_themes: list[FeedbackTheme]
    emergent_terms: list[tuple[str, int, int]]
    mixed_signal_candidates: list[MixedSignalCandidate]
    n_reached_onsite: int
    n_got_offer: int


def diagnose_onsite_to_offer(
    candidates: list[Candidate],
    scorecards: list[Scorecard],
    interviewer_outlier_threshold: float = 0.6,
) -> OnsiteLeakReport:
    overall = compute_funnel(candidates)
    overall_rate = stage_pass_rate(overall, "onsite")

    per_role = {
        role: stage_pass_rate(stats, "onsite")
        for role, stats in funnel_by_role(candidates).items()
    }

    interviewers: dict[str, InterviewerStats] = {}
    for sc in scorecards:
        if sc.stage != "onsite":
            continue
        stats = interviewers.setdefault(sc.interviewer, InterviewerStats(sc.interviewer))
        stats.onsite_interviews += 1
        if sc.is_negative:
            stats.negative_recommendations += 1

    interviewer_list = sorted(
        interviewers.values(), key=lambda s: -s.negative_rate
    )

    themes = mine_feedback_patterns(scorecards, stage="onsite")
    terms = emergent_terms(scorecards, stage="onsite")

    by_candidate = index_scorecards_by_candidate(scorecards)
    mixed: list[MixedSignalCandidate] = []
    cand_lookup = {c.candidate_id: c for c in candidates}
    for cid, sheets in by_candidate.items():
        onsite_sheets = [s for s in sheets if s.stage == "onsite"]
        if not onsite_sheets:
            continue
        positives = sum(1 for s in onsite_sheets if s.is_positive)
        negatives = sum(1 for s in onsite_sheets if s.is_negative)
        if positives == 0 or negatives == 0:
            continue  # not mixed
        cand = cand_lookup.get(cid)
        if cand is None:
            continue
        got_offer = cand.furthest_stage in {"offer", "hired"}
        veto_quotes = [s.feedback for s in onsite_sheets if s.is_negative and s.feedback][:3]
        mixed.append(
            MixedSignalCandidate(
                candidate_id=cid,
                role=cand.role,
                positives=positives,
                negatives=negatives,
                got_offer=got_offer,
                veto_quotes=veto_quotes,
            )
        )
    mixed.sort(key=lambda m: (m.got_offer, -m.positives, m.negatives))

    onsite_count = next(s.reached for s in overall if s.stage == "onsite")
    offer_count = next(s.reached for s in overall if s.stage == "offer")

    return OnsiteLeakReport(
        overall_pass_rate=overall_rate,
        per_role_pass_rate=per_role,
        interviewer_stats=interviewer_list,
        onsite_themes=themes,
        emergent_terms=terms,
        mixed_signal_candidates=mixed,
        n_reached_onsite=onsite_count,
        n_got_offer=offer_count,
    )


def interviewer_outliers(
    report: OnsiteLeakReport, threshold: float = 0.6, min_interviews: int = 3
) -> list[InterviewerStats]:
    """Interviewers whose negative rate exceeds the threshold (calibration check)."""
    return [
        s for s in report.interviewer_stats
        if s.onsite_interviews >= min_interviews and s.negative_rate >= threshold
    ]
