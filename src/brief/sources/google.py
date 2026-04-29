"""Google Calendar / Gmail / Contacts sources.

Stubs only. To activate, install the `google` extras and implement the methods
against the Google API client libraries. The brief generator will pick these
up automatically when `BRIEF_SOURCE=google`.
"""

from __future__ import annotations

from datetime import datetime

from brief.models import CalendarEvent, OpenAsk, Person, Thread


class GoogleCalendarSource:
    def __init__(self, credentials_path: str) -> None:
        self.credentials_path = credentials_path

    def upcoming(self, *, after: datetime, before: datetime) -> list[CalendarEvent]:
        raise NotImplementedError(
            "Google Calendar source is not yet wired. Install `pip install '.[google]'`, "
            "drop OAuth credentials at the path passed to the constructor, and implement "
            "the events.list call here."
        )


class GmailThreadSource:
    def __init__(self, credentials_path: str) -> None:
        self.credentials_path = credentials_path

    def recent_threads(self, *, with_person, limit: int = 3) -> list[Thread]:
        raise NotImplementedError("Gmail source not yet wired.")

    def open_asks(self, *, with_person) -> list[OpenAsk]:
        raise NotImplementedError("Gmail source not yet wired.")


class GoogleContactsSource:
    def __init__(self, credentials_path: str) -> None:
        self.credentials_path = credentials_path

    def lookup(self, *, email: str) -> Person | None:
        raise NotImplementedError("Google Contacts source not yet wired.")
