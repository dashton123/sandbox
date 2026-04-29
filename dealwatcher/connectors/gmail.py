from __future__ import annotations

import base64
import re
from datetime import datetime, timezone
from email.utils import getaddresses, parsedate_to_datetime

from ..models import Deal, Signal
from ._google import build_service


class GmailConnector:
    name = "gmail"

    def __init__(self, me_email: str | None = None):
        self.svc = build_service("gmail", "v1")
        self.me = (me_email or "").lower()

    def fetch(self, deals: list[Deal], days_back: int) -> list[Signal]:
        if self.svc is None:
            return []

        # If caller didn't pass `me`, look it up once.
        if not self.me:
            try:
                profile = self.svc.users().getProfile(userId="me").execute()
                self.me = (profile.get("emailAddress") or "").lower()
            except Exception:
                self.me = ""

        signals: list[Signal] = []
        for deal in deals:
            query = self._query_for(deal, days_back)
            if not query:
                continue
            signals.extend(self._search(deal, query))
        return signals

    def _query_for(self, deal: Deal, days_back: int) -> str:
        terms: list[str] = []
        for kw in deal.keywords:
            terms.append(f'"{kw}"')
        for c in deal.contacts:
            terms.append(f"from:{c} OR to:{c}")
        if not terms:
            return ""
        return f"newer_than:{days_back}d ({' OR '.join(terms)})"

    def _search(self, deal: Deal, query: str, max_results: int = 50) -> list[Signal]:
        out: list[Signal] = []
        resp = self.svc.users().messages().list(userId="me", q=query, maxResults=max_results).execute()
        for entry in resp.get("messages", []):
            msg = (
                self.svc.users()
                .messages()
                .get(userId="me", id=entry["id"], format="metadata",
                     metadataHeaders=["From", "To", "Cc", "Subject", "Date"])
                .execute()
            )
            sig = self._to_signal(deal, msg)
            if sig is not None:
                out.append(sig)
        return out

    def _to_signal(self, deal: Deal, msg: dict) -> Signal | None:
        headers = {h["name"]: h["value"] for h in msg.get("payload", {}).get("headers", [])}
        date_str = headers.get("Date")
        if not date_str:
            return None
        try:
            when = parsedate_to_datetime(date_str)
        except (TypeError, ValueError):
            return None
        if when.tzinfo is None:
            when = when.replace(tzinfo=timezone.utc)

        from_addrs = [a for _, a in getaddresses([headers.get("From", "")])]
        to_addrs = [a for _, a in getaddresses([headers.get("To", "") + "," + headers.get("Cc", "")])]
        from_addr = (from_addrs[0] if from_addrs else "").lower()

        is_outbound = bool(self.me) and from_addr == self.me
        channel = "email_out" if is_outbound else "email_in"

        return Signal(
            deal_id=deal.id,
            channel=channel,
            when=when,
            summary=headers.get("Subject", "(no subject)"),
            source_id=f"gmail:{msg['id']}",
            counterparty=from_addr if not is_outbound else (to_addrs[0].lower() if to_addrs else ""),
            subject=headers.get("Subject", ""),
            snippet=_clean(msg.get("snippet", "")),
        )


def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()[:500]


def decode_body(b64: str) -> str:
    """Helper for cases where you fetch full message bodies; not used by default."""
    return base64.urlsafe_b64decode(b64.encode()).decode("utf-8", errors="replace")
