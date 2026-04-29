"""CLI entrypoint: `brief now` for one-shot, `brief watch` for the daemon."""

from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import click

from brief.brief import BriefGenerator
from brief.config import Settings
from brief.delivery import render_markdown
from brief.llm import BriefLLM
from brief.scheduler import Scheduler
from brief.sources.fixture import (
    FixtureCalendarSource,
    FixtureContactsSource,
    FixtureThreadSource,
)
from brief.state import BriefStore


def _build(settings: Settings):
    if settings.source != "fixture":
        raise click.ClickException(
            f"source={settings.source!r} is not yet wired. See src/brief/sources/google.py."
        )
    fixtures: Path = settings.fixture_dir
    if not fixtures.exists():
        raise click.ClickException(
            f"Fixture dir {fixtures} not found. Set BRIEF_FIXTURE_DIR or run from the repo root."
        )

    calendar = FixtureCalendarSource(fixtures / "calendar.json", settings)
    threads = FixtureThreadSource(fixtures / "threads.json")
    contacts = FixtureContactsSource(fixtures / "contacts.json", settings)

    if not settings.anthropic_api_key:
        raise click.ClickException("ANTHROPIC_API_KEY is not set.")
    llm = BriefLLM(api_key=settings.anthropic_api_key, model=settings.model)
    generator = BriefGenerator(contacts=contacts, threads=threads, llm=llm)
    store = BriefStore(settings.state_db)
    return calendar, generator, store


def _print_brief(brief) -> None:
    click.echo(render_markdown(brief))
    click.echo("\n" + "─" * 60 + "\n")


@click.group()
def main() -> None:
    """Pre-meeting brief generator."""


@main.command("now")
@click.option(
    "--lead",
    type=int,
    default=None,
    help="Override BRIEF_LEAD_MINUTES (look this many minutes ahead).",
)
@click.option(
    "--reset",
    is_flag=True,
    help="Re-generate even if these meetings have already been briefed.",
)
def cmd_now(lead: int | None, reset: bool) -> None:
    """Generate briefs for every upcoming meeting in the lead window."""
    settings = Settings.from_env()
    calendar, generator, store = _build(settings)

    if reset:
        store.path.unlink(missing_ok=True)
        store = BriefStore(store.path)

    lead_min = lead if lead is not None else settings.lead_minutes
    now = datetime.now(timezone.utc)
    events = calendar.upcoming(after=now, before=now + timedelta(minutes=lead_min))

    if not events:
        click.echo(
            f"No meetings in the next {lead_min} minutes.\n"
            f"(Tip: edit fixtures/calendar.json — start times are UTC.)"
        )
        sys.exit(0)

    produced = 0
    for event in events:
        if store.already_briefed(event.id):
            continue
        brief = generator.generate(event)
        if brief is None:
            continue
        _print_brief(brief)
        store.mark_briefed(event.id)
        produced += 1

    if produced == 0:
        click.echo("All upcoming meetings have already been briefed. --reset to redo.")


@main.command("watch")
@click.option("--interval", type=int, default=60, help="Seconds between scans.")
def cmd_watch(interval: int) -> None:
    """Run the scheduler as a daemon — fires briefs at T-lead for every event."""
    settings = Settings.from_env()
    calendar, generator, store = _build(settings)
    scheduler = Scheduler(
        calendar=calendar,
        generator=generator,
        store=store,
        lead_minutes=settings.lead_minutes,
        deliver=_print_brief,
    )
    click.echo(
        f"Watching for meetings starting within {settings.lead_minutes} min "
        f"(scan every {interval}s). Ctrl-C to stop."
    )
    scheduler.run_forever(interval_seconds=interval)


@main.command("show")
@click.argument("event_id")
def cmd_show(event_id: str) -> None:
    """Force-generate a brief for a specific event ID, ignoring dedupe."""
    settings = Settings.from_env()
    calendar, generator, store = _build(settings)

    # Pull a wide window so we don't miss the event.
    now = datetime.now(timezone.utc)
    events = calendar.upcoming(after=now - timedelta(days=30), before=now + timedelta(days=365))
    match = next((e for e in events if e.id == event_id), None)
    if match is None:
        raise click.ClickException(f"event {event_id!r} not found in calendar source")

    brief = generator.generate(match)
    if brief is None:
        raise click.ClickException("event has no external counterpart to brief on")
    _print_brief(brief)


if __name__ == "__main__":
    main()
