from datetime import datetime, timedelta, timezone

from dealwatcher.models import Deal, Signal, StallThresholds
from dealwatcher.state import build_states


def _deal(id_="apollo", **over) -> Deal:
    base = dict(
        id=id_, name="Apollo", counterparty="Apollo", stage="diligence",
        keywords=["apollo"], stall_days=StallThresholds(7, 14, 28),
    )
    base.update(over)
    return Deal(**base)


def _sig(channel, days_ago, deal_id="apollo", subject="x"):
    when = datetime.now(timezone.utc) - timedelta(days=days_ago)
    return Signal(deal_id=deal_id, channel=channel, when=when, summary=subject,
                  source_id=f"{channel}:{days_ago}", subject=subject)


def test_no_signals_flags_everything():
    [state] = build_states([_deal()], [])
    assert state.is_stalled
    assert any("no outbound" in f for f in state.flags)
    assert any("no inbound" in f for f in state.flags)
    assert any("no meetings" in f for f in state.flags)


def test_recent_activity_clears_flags():
    sigs = [
        _sig("email_out", 2),
        _sig("email_in", 3),
        _sig("meeting", 1),
    ]
    [state] = build_states([_deal()], sigs)
    assert not state.flags
    assert state.last_outbound is not None
    assert state.last_inbound is not None
    assert state.last_meeting is not None


def test_stale_outbound_alone_flags_outbound_only():
    deal = _deal(stall_days=StallThresholds(outbound=5, inbound=14, meeting=28))
    sigs = [
        _sig("email_out", 10),  # over the 5-day threshold
        _sig("email_in", 3),
        _sig("meeting", 1),
    ]
    [state] = build_states([deal], sigs)
    assert any("no outbound" in f for f in state.flags)
    assert not any("no reply" in f for f in state.flags)


def test_future_meetings_not_counted_as_last_meeting():
    future = datetime.now(timezone.utc) + timedelta(days=5)
    sig_future = Signal(deal_id="apollo", channel="meeting", when=future,
                        summary="kickoff", source_id="cal:1")
    [state] = build_states([_deal()], [sig_future])
    assert state.last_meeting is None
    assert state.next_meeting == future


def test_signals_from_other_deals_ignored():
    [state] = build_states([_deal("apollo")], [_sig("email_out", 1, deal_id="other")])
    assert state.last_outbound is None


def test_per_deal_thresholds():
    slow = _deal(stall_days=StallThresholds(outbound=30, inbound=60, meeting=120))
    [state] = build_states([slow], [_sig("email_out", 20), _sig("email_in", 50), _sig("meeting", 100)])
    assert not state.flags
