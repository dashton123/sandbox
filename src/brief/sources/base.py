"""Source protocols.

Each source is an interface with one obvious implementation per backend
(fixture for dev, Google APIs for production). Add a new backend by
implementing the protocol — no changes needed to the brief generator.
"""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from brief.models import CalendarEvent, OpenAsk, Person, Thread


class CalendarSource(Protocol):
    def upcoming(self, *, after: datetime, before: datetime) -> list[CalendarEvent]:
        """Return events whose start time falls in [after, before)."""


class ThreadSource(Protocol):
    def recent_threads(
        self, *, with_person: Person, limit: int = 3
    ) -> list[Thread]:
        """Most recent threads with `with_person`, newest first."""

    def open_asks(self, *, with_person: Person) -> list[OpenAsk]:
        """Outstanding requests/commitments between user and `with_person`."""


class ContactsSource(Protocol):
    def lookup(self, *, email: str) -> Person | None:
        """Profile data for the given email, if known."""
