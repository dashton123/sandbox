from datetime import datetime, timedelta, timezone

from dealwatcher.brief import deal_card, monday_brief
from dealwatcher.models import Deal, Draft, Signal, StallThresholds
from dealwatcher.state import build_states


NOW = datetime(2026, 4, 27, 9, 0, tzinfo=timezone.utc)  # Monday


def _deal(id_, name):
    return Deal(id=id_, name=name, counterparty=name, stage="diligence",
                keywords=[id_], stall_days=StallThresholds(7, 14, 28))


def _sig(channel, days_ago, deal_id):
    return Signal(deal_id=deal_id, channel=channel, summary="s", source_id=f"x:{deal_id}:{days_ago}",
                  when=NOW - timedelta(days=days_ago))


def test_brief_groups_stalled_first():
    deals = [_deal("a", "Apollo"), _deal("b", "QXO")]
    sigs = [_sig("email_out", 1, "a"), _sig("email_in", 1, "a"), _sig("meeting", 1, "a")]  # b has nothing
    states = build_states(deals, sigs, now=NOW)
    text = monday_brief(states, now=NOW)
    assert "Stalled / needs attention" in text
    assert text.index("QXO") < text.index("Moving")
    assert text.index("Apollo") > text.index("Moving")


def test_brief_no_stalled_shows_holding_message():
    deals = [_deal("a", "Apollo")]
    sigs = [_sig("email_out", 1, "a"), _sig("email_in", 1, "a"), _sig("meeting", 1, "a")]
    text = monday_brief(build_states(deals, sigs, now=NOW), now=NOW)
    assert "Hold the line" in text


def test_card_includes_draft_when_provided():
    deal = _deal("a", "Apollo")
    state = build_states([deal], [_sig("email_in", 5, "a")], now=NOW)[0]
    draft = Draft(subject="Quick check on Friday", body="Body here.\n\n— You")
    text = deal_card(state, draft, now=NOW)
    assert "Quick check on Friday" in text
    assert "Body here." in text
    assert "Draft next touch" in text


def test_card_without_draft():
    deal = _deal("a", "Apollo")
    state = build_states([deal], [_sig("email_in", 5, "a")], now=NOW)[0]
    text = deal_card(state, None, now=NOW)
    assert "Draft next touch" not in text
