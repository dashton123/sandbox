import unittest

from recruiting_funnel.ingest import Scorecard
from recruiting_funnel.patterns import mine_feedback_patterns, emergent_terms


def sc(cid, rec, feedback, stage="onsite"):
    return Scorecard(
        candidate_id=cid,
        interviewer="x",
        stage=stage,
        rating=2 if rec.endswith("no") else 4,
        recommendation=rec,
        feedback=feedback,
    )


class PatternTests(unittest.TestCase):
    def test_negative_themes_dominate(self) -> None:
        scorecards = [
            sc("A", "strong_no", "Shallow design, no tradeoffs considered."),
            sc("B", "no", "Didn't consider tradeoffs and lacked depth."),
            sc("C", "yes", "Solid coding round."),
        ]
        themes = mine_feedback_patterns(scorecards)
        names = [t.theme for t in themes]
        self.assertIn("system_design_depth", names)
        sd = next(t for t in themes if t.theme == "system_design_depth")
        self.assertEqual(sd.negative_hits, 2)
        self.assertEqual(sd.positive_hits, 0)

    def test_stage_filter(self) -> None:
        scorecards = [
            sc("A", "no", "communication unclear", stage="phone_screen"),
            sc("B", "no", "got stuck on the design", stage="onsite"),
        ]
        onsite_themes = [t.theme for t in mine_feedback_patterns(scorecards, stage="onsite")]
        self.assertIn("problem_solving", onsite_themes)
        self.assertNotIn("communication", onsite_themes)

    def test_emergent_terms_skip_stopwords(self) -> None:
        scorecards = [
            sc("A", "no", "the candidate was very slow and the design was shallow"),
            sc("B", "no", "design was shallow and slow throughout"),
            sc("C", "yes", "great communicator"),
        ]
        terms = dict((t, n) for t, n, _ in emergent_terms(scorecards))
        self.assertNotIn("the", terms)
        self.assertNotIn("was", terms)
        self.assertIn("shallow", terms)


if __name__ == "__main__":
    unittest.main()
