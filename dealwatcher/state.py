"""Aggregate raw signals into per-deal state and stall flags."""

from __future__ import annotations

from datetime import datetime, timezone

from .models import Deal, DealState, Signal


def build_states(deals: list[Deal], signals: list[Signal], now: datetime | None = None) -> list[DealState]:
    now = now or datetime.now(timezone.utc)
    by_deal: dict[str, list[Signal]] = {d.id: [] for d in deals}
    for s in signals:
        if s.deal_id in by_deal:
            by_deal[s.deal_id].append(s)

    return [_state_for(d, by_deal[d.id], now) for d in deals]


def _state_for(deal: Deal, signals: list[Signal], now: datetime) -> DealState:
    past = [s for s in signals if s.when <= now]

    last_outbound = _latest(past, "email_out")
    last_inbound = _latest(past, "email_in")
    last_meeting = _latest(past, "meeting")
    last_drive_edit = _latest(past, "drive_edit")

    future_meetings = sorted(
        (s for s in signals if s.channel == "meeting" and s.when > now),
        key=lambda s: s.when,
    )
    next_meeting = future_meetings[0].when if future_meetings else None

    flags = _compute_flags(deal, now, last_outbound, last_inbound, last_meeting, next_meeting)

    return DealState(
        deal=deal,
        signals=sorted(signals, key=lambda s: s.when, reverse=True),
        last_outbound=last_outbound,
        last_inbound=last_inbound,
        last_meeting=last_meeting,
        last_drive_edit=last_drive_edit,
        next_meeting=next_meeting,
        flags=flags,
    )


def _latest(signals: list[Signal], channel: str) -> datetime | None:
    matched = [s.when for s in signals if s.channel == channel]
    return max(matched) if matched else None


def _compute_flags(
    deal: Deal,
    now: datetime,
    last_outbound: datetime | None,
    last_inbound: datetime | None,
    last_meeting: datetime | None,
    next_meeting: datetime | None,
) -> list[str]:
    flags: list[str] = []
    th = deal.stall_days

    if last_outbound is None:
        flags.append(f"no outbound on record (>{th.outbound}d)")
    elif (now - last_outbound).days > th.outbound:
        flags.append(f"no outbound from us in {(now - last_outbound).days}d (>{th.outbound}d)")

    if last_inbound is None:
        flags.append(f"no inbound on record (>{th.inbound}d)")
    elif (now - last_inbound).days > th.inbound:
        flags.append(f"no reply from {deal.counterparty} in {(now - last_inbound).days}d (>{th.inbound}d)")

    if next_meeting is None:
        if last_meeting is None:
            flags.append("no meetings on the books")
        elif (now - last_meeting).days > th.meeting:
            flags.append(f"no meeting in {(now - last_meeting).days}d and nothing scheduled")

    return flags
