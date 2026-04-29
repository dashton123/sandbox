from __future__ import annotations

from datetime import datetime, timedelta, timezone

from ..models import Deal, Signal
from ._google import build_service


class DriveConnector:
    name = "drive"

    def __init__(self):
        self.svc = build_service("drive", "v3")

    def fetch(self, deals: list[Deal], days_back: int) -> list[Signal]:
        if self.svc is None:
            return []
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days_back)).isoformat()
        signals: list[Signal] = []
        for deal in deals:
            base = deal.drive_query or self._query_from_keywords(deal)
            if not base:
                continue
            q = f"({base}) and modifiedTime > '{cutoff}' and trashed = false"
            signals.extend(self._list(deal, q))
        return signals

    def _query_from_keywords(self, deal: Deal) -> str:
        clauses = [f"name contains '{kw}'" for kw in deal.keywords if kw]
        return " or ".join(clauses)

    def _list(self, deal: Deal, q: str, page_size: int = 50) -> list[Signal]:
        resp = (
            self.svc.files()
            .list(
                q=q,
                pageSize=page_size,
                fields="files(id, name, modifiedTime, lastModifyingUser, mimeType, webViewLink)",
                orderBy="modifiedTime desc",
            )
            .execute()
        )
        out: list[Signal] = []
        for f in resp.get("files", []):
            try:
                when = datetime.fromisoformat(f["modifiedTime"].replace("Z", "+00:00"))
            except (KeyError, ValueError):
                continue
            user = (f.get("lastModifyingUser") or {}).get("emailAddress", "") or ""
            out.append(
                Signal(
                    deal_id=deal.id,
                    channel="drive_edit",
                    when=when,
                    summary=f.get("name", "(unnamed)"),
                    source_id=f"drive:{f['id']}",
                    counterparty=user,
                    subject=f.get("name", ""),
                    snippet=f.get("webViewLink", ""),
                )
            )
        return out
