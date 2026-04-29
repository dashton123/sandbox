from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

Channel = Literal["email_in", "email_out", "meeting", "drive_edit"]


@dataclass(frozen=True)
class Signal:
    """One observed event attributable to a deal."""

    deal_id: str
    channel: Channel
    when: datetime
    summary: str
    source_id: str           # gmail message id, calendar event id, drive file id
    counterparty: str = ""   # email/name of who triggered it (best-effort)
    subject: str = ""        # for email/meeting; "" for drive
    snippet: str = ""        # for email; first ~500 chars of body or description


@dataclass
class StallThresholds:
    outbound: int = 7
    inbound: int = 14
    meeting: int = 28

    @classmethod
    def from_dict(cls, d: dict | None, defaults: "StallThresholds") -> "StallThresholds":
        if not d:
            return defaults
        return cls(
            outbound=int(d.get("outbound", defaults.outbound)),
            inbound=int(d.get("inbound", defaults.inbound)),
            meeting=int(d.get("meeting", defaults.meeting)),
        )


@dataclass
class Deal:
    id: str
    name: str
    counterparty: str
    stage: str
    keywords: list[str] = field(default_factory=list)
    contacts: list[str] = field(default_factory=list)
    drive_query: str | None = None
    stall_days: StallThresholds = field(default_factory=StallThresholds)


@dataclass
class Draft:
    """A drafted next-touch email."""

    subject: str
    body: str


@dataclass
class DealState:
    deal: Deal
    signals: list[Signal]
    last_outbound: datetime | None
    last_inbound: datetime | None
    last_meeting: datetime | None
    last_drive_edit: datetime | None
    next_meeting: datetime | None
    flags: list[str]

    @property
    def last_touch(self) -> datetime | None:
        candidates = [
            t for t in (self.last_outbound, self.last_inbound, self.last_meeting, self.last_drive_edit)
            if t is not None
        ]
        return max(candidates) if candidates else None

    @property
    def is_stalled(self) -> bool:
        return bool(self.flags)
