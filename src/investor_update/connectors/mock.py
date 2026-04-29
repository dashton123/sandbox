from datetime import date

from investor_update.models import (
    ARRSnapshot,
    Deal,
    DealMovement,
    Hire,
    Win,
)


class MockARRConnector:
    def fetch(self, period_start: date, period_end: date) -> ARRSnapshot:
        return ARRSnapshot(
            current_arr=4_820_000,
            prior_month_arr=4_410_000,
            new_arr=380_000,
            expansion_arr=95_000,
            churned_arr=65_000,
        )


class MockDealConnector:
    def fetch(self, period_start: date, period_end: date) -> DealMovement:
        return DealMovement(
            closed_won=[
                Deal("Northwind Logistics", "Closed Won", 180_000, "Multi-year, expanding from pilot"),
                Deal("Acme Robotics", "Closed Won", 120_000, "Replaced incumbent"),
                Deal("Helios Energy", "Closed Won", 80_000, ""),
            ],
            closed_lost=[
                Deal("Globex", "Closed Lost", 90_000, "Lost on price; will revisit Q3"),
            ],
            advanced_to_late_stage=[
                Deal("Stark Industries", "Procurement", 250_000, "Verbal yes, contracts in legal"),
                Deal("Wayne Mfg", "Negotiation", 140_000, ""),
            ],
            new_pipeline=[
                Deal("Initech", "Discovery", 60_000, "Inbound from Series B announcement"),
                Deal("Pied Piper", "Demo Scheduled", 75_000, ""),
                Deal("Soylent Corp", "Discovery", 110_000, ""),
            ],
        )


class MockHireConnector:
    def fetch(self, period_start: date, period_end: date) -> list[Hire]:
        return [
            Hire("Priya Shah", "Staff Engineer, Platform", "Engineering", date(2026, 4, 7)),
            Hire("Marcus Lee", "Account Executive, Mid-Market", "Sales", date(2026, 4, 14)),
            Hire("Diana Chen", "Product Designer", "Product", date(2026, 4, 21)),
        ]


class MockWinConnector:
    def fetch(self, period_start: date, period_end: date) -> list[Win]:
        return [
            Win(
                "Shipped v2 of the ingestion pipeline",
                "Cut p95 latency from 8s to 1.2s; unblocks the Stark deal and three other procurement reviews.",
            ),
            Win(
                "SOC 2 Type II report delivered",
                "Removed the #1 procurement blocker we hit in Q1.",
            ),
            Win(
                "First customer crossed $250K ARR",
                "Northwind expanded from a 3-seat pilot to enterprise after the v2 launch.",
            ),
        ]
