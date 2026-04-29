"""Top-level pipeline: fetch from connectors, aggregate, return states."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path

from .config import DEFAULT_CACHE_PATH, load_deals
from .connectors import CacheConnector, CalendarConnector, DriveConnector, GmailConnector
from .connectors.base import Connector
from .models import DealState
from .state import build_states


def default_connectors(cache_path: Path | str | None = None) -> list[Connector]:
    """Build the standard connector set: Gmail, Drive, Calendar, plus a cache fallback.

    Each Google connector self-disables if no creds are configured (returns []
    from fetch), so this is safe to call without a configured Google client.
    """
    me = os.environ.get("DEALWATCH_USER_EMAIL", "")
    return [
        GmailConnector(me_email=me),
        DriveConnector(),
        CalendarConnector(),
        CacheConnector(cache_path or DEFAULT_CACHE_PATH),
    ]


def collect(
    deals_path: Path | str | None = None,
    days_back: int = 30,
    connectors: list[Connector] | None = None,
    now: datetime | None = None,
) -> list[DealState]:
    deals = load_deals(deals_path) if deals_path else load_deals()
    connectors = connectors if connectors is not None else default_connectors()

    all_signals = []
    for c in connectors:
        try:
            all_signals.extend(c.fetch(deals, days_back))
        except Exception as e:
            # Don't let one connector kill the run. Surface, continue.
            print(f"[warn] connector {c.name} failed: {e}")

    return build_states(deals, all_signals, now=now or datetime.now(timezone.utc))
