from __future__ import annotations

from typing import Protocol

from ..models import Deal, Signal


class Connector(Protocol):
    """A source of signals.

    Implementations fetch from one provider (Gmail, Drive, Calendar, ...) and
    return deal-attributed signals across the requested lookback window.
    """

    name: str

    def fetch(self, deals: list[Deal], days_back: int) -> list[Signal]: ...
