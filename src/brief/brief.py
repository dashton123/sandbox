"""Orchestration: pull data → call LLM → assemble Brief."""

from __future__ import annotations

from brief.llm import BriefLLM
from brief.models import Brief, CalendarEvent
from brief.sources.base import CalendarSource, ContactsSource, ThreadSource


class BriefGenerator:
    def __init__(
        self,
        *,
        contacts: ContactsSource,
        threads: ThreadSource,
        llm: BriefLLM,
    ) -> None:
        self.contacts = contacts
        self.threads = threads
        self.llm = llm

    def generate(self, event: CalendarEvent) -> Brief | None:
        counterpart = event.primary_counterpart
        if counterpart is None:
            return None

        # Enrich from contacts if available — calendar attendee data is sparse.
        enriched = self.contacts.lookup(email=counterpart.email)
        if enriched is not None:
            counterpart = enriched

        recent = self.threads.recent_threads(with_person=counterpart, limit=3)
        asks = self.threads.open_asks(with_person=counterpart)

        result = self.llm.draft(
            event=event, counterpart=counterpart, threads=recent, asks=asks
        )
        return Brief(
            event=event,
            counterpart=counterpart,
            threads=tuple(recent),
            open_asks=tuple(asks),
            talking_points=result.talking_points,
            summary=result.summary,
        )
