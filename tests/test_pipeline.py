"""End-to-end test that exercises every layer except the live LLM call."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

from brief.brief import BriefGenerator
from brief.config import Settings
from brief.delivery import render_markdown
from brief.llm import LLMResult
from brief.models import Brief
from brief.scheduler import Scheduler
from brief.sources.fixture import (
    FixtureCalendarSource,
    FixtureContactsSource,
    FixtureThreadSource,
)
from brief.state import BriefStore


FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


class FakeLLM:
    """Stand-in for BriefLLM — deterministic, no network."""

    def __init__(self):
        self.calls = []

    def draft(self, *, event, counterpart, threads, asks):
        self.calls.append((event.id, counterpart.email, len(threads), len(asks)))
        return LLMResult(
            summary=f"Briefing for {counterpart.name}: {len(asks)} open asks.",
            talking_points=(
                "Point 1 grounded in recent thread.",
                "Point 2 about an open ask.",
                "Point 3 (speculative).",
            ),
            cache_read_tokens=0,
            cache_write_tokens=0,
        )


def _settings(tmp_path: Path) -> Settings:
    return Settings(
        anthropic_api_key="test",
        source="fixture",
        lead_minutes=60 * 24,
        vips=frozenset({"ginni", "eric", "elad"}),
        state_db=tmp_path / "state.sqlite",
        fixture_dir=FIXTURES,
        model="claude-opus-4-7",
    )


def test_vip_detection():
    s = Settings(
        anthropic_api_key="x",
        source="fixture",
        lead_minutes=30,
        vips=frozenset({"ginni", "eric", "elad"}),
        state_db=Path("/tmp/x"),
        fixture_dir=FIXTURES,
        model="claude-opus-4-7",
    )
    assert s.is_vip("ginni.r@example.com")
    assert s.is_vip("Eric Schmidt")
    assert not s.is_vip("jane.park@example.com")


def test_calendar_window_filters(tmp_path: Path):
    s = _settings(tmp_path)
    cal = FixtureCalendarSource(FIXTURES / "calendar.json", s)
    # Window covers all fixture events on 2026-04-29
    events = cal.upcoming(
        after=datetime(2026, 4, 29, 0, 0, tzinfo=timezone.utc),
        before=datetime(2026, 4, 30, 0, 0, tzinfo=timezone.utc),
    )
    assert len(events) == 5
    # Tighter window — just Ginni's slot
    only_ginni = cal.upcoming(
        after=datetime(2026, 4, 29, 14, 0, tzinfo=timezone.utc),
        before=datetime(2026, 4, 29, 16, 0, tzinfo=timezone.utc),
    )
    ids = [e.id for e in only_ginni]
    assert "evt_ginni_001" in ids
    assert "evt_eric_001" not in ids


def test_generate_for_ginni(tmp_path: Path):
    s = _settings(tmp_path)
    cal = FixtureCalendarSource(FIXTURES / "calendar.json", s)
    threads = FixtureThreadSource(FIXTURES / "threads.json")
    contacts = FixtureContactsSource(FIXTURES / "contacts.json", s)
    fake_llm = FakeLLM()
    gen = BriefGenerator(contacts=contacts, threads=threads, llm=fake_llm)

    events = cal.upcoming(
        after=datetime(2026, 4, 29, 0, 0, tzinfo=timezone.utc),
        before=datetime(2026, 4, 30, 0, 0, tzinfo=timezone.utc),
    )
    ginni_event = next(e for e in events if e.id == "evt_ginni_001")
    brief = gen.generate(ginni_event)
    assert brief is not None
    assert brief.counterpart.is_vip is True
    assert len(brief.threads) == 3  # capped at 3
    assert len(brief.open_asks) == 2
    assert len(brief.talking_points) == 3
    assert "ginni" in brief.counterpart.email.lower()


def test_internal_meeting_is_skipped(tmp_path: Path):
    s = _settings(tmp_path)
    cal = FixtureCalendarSource(FIXTURES / "calendar.json", s)
    threads = FixtureThreadSource(FIXTURES / "threads.json")
    contacts = FixtureContactsSource(FIXTURES / "contacts.json", s)
    gen = BriefGenerator(contacts=contacts, threads=threads, llm=FakeLLM())

    events = cal.upcoming(
        after=datetime(2026, 4, 29, 0, 0, tzinfo=timezone.utc),
        before=datetime(2026, 4, 30, 0, 0, tzinfo=timezone.utc),
    )
    eng = next(e for e in events if e.id == "evt_team_001")
    assert gen.generate(eng) is None  # no external counterpart


def test_dedupe_via_store(tmp_path: Path):
    s = _settings(tmp_path)
    cal = FixtureCalendarSource(FIXTURES / "calendar.json", s)
    threads = FixtureThreadSource(FIXTURES / "threads.json")
    contacts = FixtureContactsSource(FIXTURES / "contacts.json", s)
    gen = BriefGenerator(contacts=contacts, threads=threads, llm=FakeLLM())
    store = BriefStore(s.state_db)

    delivered: list[Brief] = []
    sched = Scheduler(
        calendar=cal,
        generator=gen,
        store=store,
        lead_minutes=24 * 60,
        deliver=delivered.append,
    )

    fixed_now = datetime(2026, 4, 29, 0, 0, tzinfo=timezone.utc)
    first = sched.tick(now=fixed_now)
    second = sched.tick(now=fixed_now)
    assert len(first) >= 1
    assert second == []  # all deduped


def test_render_markdown_includes_vip_marker(tmp_path: Path):
    s = _settings(tmp_path)
    cal = FixtureCalendarSource(FIXTURES / "calendar.json", s)
    threads = FixtureThreadSource(FIXTURES / "threads.json")
    contacts = FixtureContactsSource(FIXTURES / "contacts.json", s)
    gen = BriefGenerator(contacts=contacts, threads=threads, llm=FakeLLM())

    events = cal.upcoming(
        after=datetime(2026, 4, 29, 0, 0, tzinfo=timezone.utc),
        before=datetime(2026, 4, 30, 0, 0, tzinfo=timezone.utc),
    )
    ginni_event = next(e for e in events if e.id == "evt_ginni_001")
    brief = gen.generate(ginni_event)
    md = render_markdown(brief)
    assert "Ginni" in md
    assert "⭐" in md
    assert "Talking points" in md
    assert "Open asks" in md
