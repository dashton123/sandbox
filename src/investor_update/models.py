from dataclasses import dataclass, field
from datetime import date


@dataclass
class ARRSnapshot:
    current_arr: float
    prior_month_arr: float
    new_arr: float
    expansion_arr: float
    churned_arr: float

    @property
    def net_new_arr(self) -> float:
        return self.new_arr + self.expansion_arr - self.churned_arr

    @property
    def growth_pct(self) -> float:
        if self.prior_month_arr == 0:
            return 0.0
        return (self.current_arr - self.prior_month_arr) / self.prior_month_arr * 100


@dataclass
class Deal:
    name: str
    stage: str
    arr: float
    note: str = ""


@dataclass
class DealMovement:
    closed_won: list[Deal] = field(default_factory=list)
    closed_lost: list[Deal] = field(default_factory=list)
    advanced_to_late_stage: list[Deal] = field(default_factory=list)
    new_pipeline: list[Deal] = field(default_factory=list)


@dataclass
class Hire:
    name: str
    role: str
    team: str
    start_date: date


@dataclass
class Win:
    headline: str
    detail: str = ""


@dataclass
class MonthlySnapshot:
    period_label: str  # e.g. "April 2026"
    arr: ARRSnapshot
    deals: DealMovement
    hires: list[Hire]
    wins: list[Win]
