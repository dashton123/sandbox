from __future__ import annotations

from datetime import datetime, timedelta, timezone

from ..models import Deal, Signal
from ._google import build_service


class CalendarConnector:
    name = "calendar"

    def __init__(self):
        self.svc = build_service("calendar", "v3")

    def fetch(self, deals: list[Deal], days_back: int) -> list[Signal]:
        """Returns past meetings within `days_back` AND upcoming meetings up to 60 days out.

        Future events become signals with `channel='meeting'` and a `when` in the
        future; the state aggregator picks the next one out via `next_meeting`.
        """
        if self.svc is None:
            return []
        now = datetime.now(timezone.utc)
        time_min = (now - timedelta(days=days_back)).isoformat()
        time_max = (now + timedelta(days=60)).isoformat()

        events = self._list_events(time_min, time_max)
        signals: list[Signal] = []
        for ev in events:
            for deal in deals:
                if self._matches(deal, ev):
                    sig = self._to_signal(deal, ev)
                    if sig:
                        signals.append(sig)
                    break
        return signals

    def _list_events(self, time_min: str, time_max: str) -> list[dict]:
        out: list[dict] = []
        page_token = None
        while True:
            resp = (
                self.svc.events()
                .list(
                    calendarId="primary",
                    timeMin=time_min,
                    timeMax=time_max,
                    singleEvents=True,
                    orderBy="startTime",
                    pageToken=page_token,
                    maxResults=250,
                )
                .execute()
            )
            out.extend(resp.get("items", []))
            page_token = resp.get("nextPageToken")
            if not page_token:
                break
        return out

    def _matches(self, deal: Deal, ev: dict) -> bool:
        haystack_parts = [
            ev.get("summary", ""),
            ev.get("description", ""),
            ev.get("location", ""),
        ]
        for a in ev.get("attendees", []) or []:
            haystack_parts.append(a.get("email", ""))
            haystack_parts.append(a.get("displayName", ""))
        haystack = " ".join(haystack_parts).lower()

        for kw in deal.keywords:
            if kw.lower() in haystack:
                return True
        for contact in deal.contacts:
            if contact.lower() in haystack:
                return True
        return False

    def _to_signal(self, deal: Deal, ev: dict) -> Signal | None:
        start = ev.get("start", {})
        when_str = start.get("dateTime") or start.get("date")
        if not when_str:
            return None
        try:
            when = datetime.fromisoformat(when_str.replace("Z", "+00:00"))
        except ValueError:
            return None
        if when.tzinfo is None:
            when = when.replace(tzinfo=timezone.utc)

        attendees = ev.get("attendees", []) or []
        counterparty = ""
        for a in attendees:
            if not a.get("self") and a.get("email"):
                counterparty = a["email"]
                break

        return Signal(
            deal_id=deal.id,
            channel="meeting",
            when=when,
            summary=ev.get("summary", "(no title)"),
            source_id=f"calendar:{ev.get('id', '')}",
            counterparty=counterparty,
            subject=ev.get("summary", ""),
            snippet=(ev.get("description") or "")[:500],
        )
