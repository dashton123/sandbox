import unittest

from recruiting_funnel.funnel import compute_funnel, stage_pass_rate
from recruiting_funnel.ingest import Candidate
from recruiting_funnel.stages import STAGES


def _c(cid: str, furthest: str, outcome: str = "rejected") -> Candidate:
    return Candidate(
        candidate_id=cid,
        role="Backend Engineer",
        source="inbound",
        furthest_stage=furthest,
        outcome=outcome,
    )


class FunnelTests(unittest.TestCase):
    def test_reached_counts_are_monotonically_decreasing(self) -> None:
        candidates = [
            _c("A", "applied"),
            _c("B", "phone_screen"),
            _c("C", "onsite"),
            _c("D", "offer", "in_progress"),
            _c("E", "hired", "hired"),
        ]
        stats = compute_funnel(candidates)
        reached = [s.reached for s in stats]
        self.assertEqual(reached, sorted(reached, reverse=True))
        self.assertEqual(stats[0].reached, 5)  # all reached `applied`
        self.assertEqual(stats[-1].reached, 1)  # only one hired

    def test_pass_rate_at_onsite(self) -> None:
        # 4 reached onsite, 2 advanced to offer => 50% pass rate
        candidates = [
            _c("A", "onsite"),
            _c("B", "onsite"),
            _c("C", "offer", "in_progress"),
            _c("D", "hired", "hired"),
        ]
        stats = compute_funnel(candidates)
        self.assertAlmostEqual(stage_pass_rate(stats, "onsite"), 0.5)

    def test_final_stage_pass_rate_is_one(self) -> None:
        candidates = [_c("A", "hired", "hired")]
        stats = compute_funnel(candidates)
        # final stage advanced == reached, so pass rate is 1.0
        self.assertAlmostEqual(stats[-1].pass_rate, 1.0)

    def test_stages_present_in_order(self) -> None:
        stats = compute_funnel([_c("A", "applied")])
        self.assertEqual(tuple(s.stage for s in stats), STAGES)


if __name__ == "__main__":
    unittest.main()
