"""Pattern-mine interviewer scorecard feedback for recurring themes.

Approach: tokenize feedback into n-grams (1- and 2-grams), score each against a
curated list of recruiting concern phrases, and surface terms that are
disproportionately common in negative scorecards relative to positive ones.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Iterable

from .ingest import Scorecard

# Curated recruiting-domain phrases worth flagging when seen in feedback.
# Each entry is a (theme_name, [phrase aliases]) pair. Aliases are lowercased
# substrings; if any alias appears in the feedback the theme is hit.
DOMAIN_THEMES: dict[str, tuple[str, ...]] = {
    "communication": ("communication", "unclear", "rambl", "couldn't explain", "hard to follow"),
    "system_design_depth": (
        "system design",
        "scalability",
        "didn't consider tradeoffs",
        "shallow design",
        "no tradeoffs",
    ),
    "coding_speed": ("too slow", "ran out of time", "didn't finish", "slow to code"),
    "coding_correctness": ("bugs", "incorrect", "didn't compile", "off-by-one", "edge cases"),
    "problem_solving": ("got stuck", "needed hints", "didn't ask clarifying", "jumped to code"),
    "seniority_concern": ("not senior", "junior level", "lacked depth", "lacks ownership"),
    "culture_fit": ("culture", "collaboration", "team fit", "abrasive", "dismissive"),
    "domain_knowledge": ("no domain", "unfamiliar with", "didn't know", "missing fundamentals"),
    "ownership": ("no ownership", "passive", "waited for", "didn't drive"),
    "leadership": ("not a leader", "no leadership", "didn't lead", "lacked vision"),
}

STOPWORDS = frozenset(
    """
    a an the and or but if then so of in on at to for from with without by as is are was were
    be been being have has had do does did this that these those i you he she it we they
    not no nor very just really also too quite somewhat would could should might may will
    candidate interviewer interview onsite phone screen technical role team
    """.split()
)


@dataclass
class FeedbackTheme:
    theme: str
    negative_hits: int = 0
    positive_hits: int = 0
    example_quotes: list[str] = field(default_factory=list)

    @property
    def total(self) -> int:
        return self.negative_hits + self.positive_hits

    @property
    def negative_share(self) -> float:
        if self.total == 0:
            return 0.0
        return self.negative_hits / self.total


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def mine_feedback_patterns(
    scorecards: Iterable[Scorecard],
    stage: str | None = None,
) -> list[FeedbackTheme]:
    """Return themes hit in feedback, ordered by negative share then frequency.

    If `stage` is given, only feedback at that stage is considered.
    """
    themes: dict[str, FeedbackTheme] = {
        name: FeedbackTheme(theme=name) for name in DOMAIN_THEMES
    }

    for sc in scorecards:
        if stage is not None and sc.stage != stage:
            continue
        if not sc.feedback:
            continue
        text = _normalize(sc.feedback)
        for theme_name, aliases in DOMAIN_THEMES.items():
            if any(alias in text for alias in aliases):
                t = themes[theme_name]
                if sc.is_negative:
                    t.negative_hits += 1
                    if len(t.example_quotes) < 3:
                        t.example_quotes.append(sc.feedback)
                elif sc.is_positive:
                    t.positive_hits += 1

    hit = [t for t in themes.values() if t.total > 0]
    hit.sort(key=lambda t: (-t.negative_share, -t.negative_hits))
    return hit


def emergent_terms(
    scorecards: Iterable[Scorecard],
    stage: str | None = None,
    top_n: int = 10,
    min_count: int = 2,
) -> list[tuple[str, int, int]]:
    """Find words/bigrams over-represented in negative vs positive feedback.

    Returns list of (term, negative_count, positive_count) tuples for terms that
    appear at least `min_count` times in negative feedback and more often in
    negative than positive.
    """
    neg = Counter()
    pos = Counter()
    for sc in scorecards:
        if stage is not None and sc.stage != stage:
            continue
        if not sc.feedback:
            continue
        tokens = [
            tok for tok in re.findall(r"[a-z][a-z\-']+", sc.feedback.lower())
            if tok not in STOPWORDS and len(tok) > 2
        ]
        bigrams = [f"{a} {b}" for a, b in zip(tokens, tokens[1:])]
        target = neg if sc.is_negative else pos if sc.is_positive else None
        if target is None:
            continue
        for term in tokens + bigrams:
            target[term] += 1

    candidates = [
        (term, n, pos.get(term, 0))
        for term, n in neg.items()
        if n >= min_count and n > pos.get(term, 0)
    ]
    candidates.sort(key=lambda row: (-(row[1] - row[2]), -row[1]))
    return candidates[:top_n]
