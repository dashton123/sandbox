from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from ..models import Deal, Signal


class CacheConnector:
    """Reads pre-collected signals from a JSON file.

    Format:
      {"signals": [{"deal_id": "apollo", "channel": "email_in", "when": "ISO-8601", ...}, ...]}

    If a `signals` entry omits `deal_id`, the connector tries to attribute it via
    keyword/contact match against summary+snippet+counterparty.

    Useful for tests, demo runs, or when you've exported signals from another
    pipeline. Falls back gracefully if the file is missing.
    """

    name = "cache"

    def __init__(self, path: Path | str):
        self.path = Path(path)

    def fetch(self, deals: list[Deal], days_back: int) -> list[Signal]:
        if not self.path.exists():
            return []
        raw = json.loads(self.path.read_text())
        cutoff = datetime.now(timezone.utc) - timedelta(days=days_back)
        deals_by_id = {d.id: d for d in deals}

        out: list[Signal] = []
        for entry in raw.get("signals", []):
            try:
                when = datetime.fromisoformat(entry["when"])
            except (KeyError, ValueError):
                continue
            if when.tzinfo is None:
                when = when.replace(tzinfo=timezone.utc)
            if when < cutoff:
                continue

            deal_id = entry.get("deal_id") or self._attribute(entry, deals)
            if not deal_id or deal_id not in deals_by_id:
                continue

            out.append(
                Signal(
                    deal_id=deal_id,
                    channel=entry["channel"],
                    when=when,
                    summary=entry.get("summary", ""),
                    source_id=entry.get("source_id", ""),
                    counterparty=entry.get("counterparty", ""),
                    subject=entry.get("subject", ""),
                    snippet=entry.get("snippet", ""),
                )
            )
        return out

    def _attribute(self, entry: dict, deals: list[Deal]) -> str | None:
        haystack = " ".join(
            str(entry.get(k, "")) for k in ("summary", "subject", "snippet", "counterparty")
        ).lower()
        for d in deals:
            for kw in d.keywords:
                if kw.lower() in haystack:
                    return d.id
            for c in d.contacts:
                if c.lower() in haystack:
                    return d.id
        return None
