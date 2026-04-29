import unittest
from pathlib import Path

from recruiting_funnel.ingest import load_candidates, load_scorecards
from recruiting_funnel.leak import diagnose_onsite_to_offer, interviewer_outliers

DATA = Path(__file__).resolve().parent.parent / "data"


class LeakTests(unittest.TestCase):
    def setUp(self) -> None:
        self.candidates = load_candidates(DATA / "candidates.csv")
        self.scorecards = load_scorecards(DATA / "scorecards.csv")
        self.report = diagnose_onsite_to_offer(self.candidates, self.scorecards)

    def test_overall_rate_below_one(self) -> None:
        self.assertGreater(self.report.n_reached_onsite, self.report.n_got_offer)
        self.assertLess(self.report.overall_pass_rate, 1.0)

    def test_per_role_present(self) -> None:
        self.assertIn("Backend Engineer", self.report.per_role_pass_rate)

    def test_reza_is_an_outlier(self) -> None:
        # Sample data is constructed so reza is the calibration outlier.
        names = {s.name for s in interviewer_outliers(self.report, threshold=0.5)}
        self.assertIn("reza", names)

    def test_mixed_signal_queue_nonempty(self) -> None:
        self.assertTrue(self.report.mixed_signal_candidates)

    def test_themes_include_design_depth(self) -> None:
        names = {t.theme for t in self.report.onsite_themes}
        self.assertIn("system_design_depth", names)


if __name__ == "__main__":
    unittest.main()
