"""Domain models. Plain dataclasses — no ORM, no validation framework."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class Person:
    email: str
    name: str | None = None
    title: str | None = None
    company: str | None = None
    notes: str | None = None
    is_vip: bool = False


@dataclass(frozen=True)
class Thread:
    """A recent email/Slack thread with the attendee."""

    subject: str
    snippet: str
    last_message_at: datetime
    direction: str  # "inbound" | "outbound" | "mixed"


@dataclass(frozen=True)
class OpenAsk:
    """Something the user owes the attendee, or vice versa."""

    description: str
    owed_by: str  # "me" | "them"
    raised_at: datetime


@dataclass(frozen=True)
class CalendarEvent:
    id: str
    title: str
    start: datetime
    end: datetime
    attendees: tuple[Person, ...]
    description: str | None = None
    location: str | None = None

    @property
    def primary_counterpart(self) -> Person | None:
        """The non-self attendee most worth briefing on. VIPs win ties."""
        externals = [a for a in self.attendees if not _is_self(a)]
        if not externals:
            return None
        externals.sort(key=lambda p: (not p.is_vip, p.email))
        return externals[0]


@dataclass
class Brief:
    event: CalendarEvent
    counterpart: Person
    threads: tuple[Thread, ...]
    open_asks: tuple[OpenAsk, ...]
    talking_points: tuple[str, ...]
    summary: str
    generated_at: datetime = field(default_factory=_utcnow)


def _is_self(person: Person) -> bool:
    """Heuristic: emails containing the configured user domain are 'self'.

    Real implementations should pass the user's own email through config and
    compare exactly. This module-level helper is used only by
    `CalendarEvent.primary_counterpart` for fixture-driven demos.
    """
    return person.email.endswith("@me.local")
