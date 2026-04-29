from datetime import date
from calendar import monthrange

from investor_update.connectors.base import (
    ARRConnector,
    DealConnector,
    HireConnector,
    WinConnector,
)
from investor_update.models import MonthlySnapshot


_MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]


def month_bounds(year: int, month: int) -> tuple[date, date]:
    last = monthrange(year, month)[1]
    return date(year, month, 1), date(year, month, last)


def collect_snapshot(
    year: int,
    month: int,
    arr: ARRConnector,
    deals: DealConnector,
    hires: HireConnector,
    wins: WinConnector,
) -> MonthlySnapshot:
    start, end = month_bounds(year, month)
    return MonthlySnapshot(
        period_label=f"{_MONTH_NAMES[month - 1]} {year}",
        arr=arr.fetch(start, end),
        deals=deals.fetch(start, end),
        hires=hires.fetch(start, end),
        wins=wins.fetch(start, end),
    )
