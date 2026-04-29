"""Recruiting funnel analyzer."""
from .ingest import load_candidates, load_scorecards, Candidate, Scorecard
from .funnel import compute_funnel, StageStats
from .patterns import mine_feedback_patterns, FeedbackTheme
from .leak import diagnose_onsite_to_offer, OnsiteLeakReport

__all__ = [
    "load_candidates",
    "load_scorecards",
    "Candidate",
    "Scorecard",
    "compute_funnel",
    "StageStats",
    "mine_feedback_patterns",
    "FeedbackTheme",
    "diagnose_onsite_to_offer",
    "OnsiteLeakReport",
]
