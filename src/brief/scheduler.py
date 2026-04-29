"""Lookahead scheduler.

Every tick: ask the calendar for events starting between now and now+lead.
For each event we haven't briefed, generate the brief and deliver it.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from datetime import datetime, timedelta, timezone

from brief.brief import BriefGenerator
from brief.models import Brief
from brief.sources.base import CalendarSource
from brief.state import BriefStore


class Scheduler:
    def __init__(
        self,
        *,
        calendar: CalendarSource,
        generator: BriefGenerator,
        store: BriefStore,
        lead_minutes: int,
        deliver: Callable[[Brief], None],
    ) -> None:
        self.calendar = calendar
        self.generator = generator
        self.store = store
        self.lead_minutes = lead_minutes
        self.deliver = deliver

    def tick(self, *, now: datetime | None = None) -> list[Brief]:
        """Run one pass. Returns briefs generated this tick."""
        now = now or datetime.now(timezone.utc)
        window_end = now + timedelta(minutes=self.lead_minutes)
        events = self.calendar.upcoming(after=now, before=window_end)

        produced: list[Brief] = []
        for event in events:
            if self.store.already_briefed(event.id):
                continue
            brief = self.generator.generate(event)
            if brief is None:
                continue
            self.deliver(brief)
            self.store.mark_briefed(event.id)
            produced.append(brief)
        return produced

    def run_forever(self, *, interval_seconds: int = 60) -> None:
        while True:
            try:
                self.tick()
            except Exception as exc:  # noqa: BLE001
                # A failing tick must not kill the daemon — log and keep going.
                print(f"[scheduler] tick failed: {exc!r}")
            time.sleep(interval_seconds)
