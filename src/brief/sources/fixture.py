"""JSON-fixture-backed sources. Lets the whole pipeline run with no API keys
beyond ANTHROPIC_API_KEY — useful for development, demos, and tests.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from dateutil import parser as dateparser

from brief.config import Settings
from brief.models import CalendarEvent, OpenAsk, Person, Thread


def _parse_dt(s: str) -> datetime:
    return dateparser.isoparse(s)


def _person(d: dict, settings: Settings) -> Person:
    email = d["email"]
    name = d.get("name")
    is_vip = settings.is_vip(email) or (name is not None and settings.is_vip(name))
    return Person(
        email=email,
        name=name,
        title=d.get("title"),
        company=d.get("company"),
        notes=d.get("notes"),
        is_vip=is_vip,
    )


class FixtureCalendarSource:
    def __init__(self, path: Path, settings: Settings) -> None:
        self.path = path
        self.settings = settings

    def upcoming(self, *, after: datetime, before: datetime) -> list[CalendarEvent]:
        raw = json.loads(self.path.read_text())
        events: list[CalendarEvent] = []
        for e in raw:
            start = _parse_dt(e["start"])
            if not (after <= start < before):
                continue
            events.append(
                CalendarEvent(
                    id=e["id"],
                    title=e["title"],
                    start=start,
                    end=_parse_dt(e["end"]),
                    attendees=tuple(_person(a, self.settings) for a in e["attendees"]),
                    description=e.get("description"),
                    location=e.get("location"),
                )
            )
        events.sort(key=lambda ev: ev.start)
        return events


class FixtureThreadSource:
    def __init__(self, path: Path) -> None:
        self.path = path

    def recent_threads(self, *, with_person: Person, limit: int = 3) -> list[Thread]:
        raw = json.loads(self.path.read_text())
        bucket = raw.get("threads", {}).get(with_person.email, [])
        threads = [
            Thread(
                subject=t["subject"],
                snippet=t["snippet"],
                last_message_at=_parse_dt(t["last_message_at"]),
                direction=t.get("direction", "mixed"),
            )
            for t in bucket
        ]
        threads.sort(key=lambda t: t.last_message_at, reverse=True)
        return threads[:limit]

    def open_asks(self, *, with_person: Person) -> list[OpenAsk]:
        raw = json.loads(self.path.read_text())
        bucket = raw.get("open_asks", {}).get(with_person.email, [])
        return [
            OpenAsk(
                description=a["description"],
                owed_by=a["owed_by"],
                raised_at=_parse_dt(a["raised_at"]),
            )
            for a in bucket
        ]


class FixtureContactsSource:
    def __init__(self, path: Path, settings: Settings) -> None:
        self.path = path
        self.settings = settings

    def lookup(self, *, email: str) -> Person | None:
        raw = json.loads(self.path.read_text())
        match = next((c for c in raw if c["email"].lower() == email.lower()), None)
        if match is None:
            return None
        return _person(match, self.settings)
