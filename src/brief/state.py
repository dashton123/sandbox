"""SQLite-backed dedupe — a meeting at T-30 should only fire once.

Stores `(event_id, briefed_at)`. Restartable: lose the DB and you'll re-brief
upcoming meetings, which is the safe failure mode.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


_SCHEMA = """
CREATE TABLE IF NOT EXISTS briefed (
    event_id   TEXT PRIMARY KEY,
    briefed_at TEXT NOT NULL
);
"""


class BriefStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        with self._conn() as conn:
            conn.executescript(_SCHEMA)

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(self.path)
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def already_briefed(self, event_id: str) -> bool:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT 1 FROM briefed WHERE event_id = ?", (event_id,)
            ).fetchone()
            return row is not None

    def mark_briefed(self, event_id: str, when: datetime | None = None) -> None:
        when = when or datetime.now(timezone.utc)
        with self._conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO briefed(event_id, briefed_at) VALUES (?, ?)",
                (event_id, when.isoformat()),
            )
