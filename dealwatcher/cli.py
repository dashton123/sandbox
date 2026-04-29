"""dealwatch — command-line entry point."""

from __future__ import annotations

import sys
from pathlib import Path

import click

from .brief import deal_card, monday_brief
from .config import DEFAULT_DEALS_PATH, DEFAULT_VOICE_PATH, load_voice
from .pipeline import collect


@click.group()
def main() -> None:
    """Deal pipeline watcher: brief, card, draft."""


@main.command()
@click.option("--days", default=30, show_default=True, help="Lookback window for signals.")
@click.option("--deals", "deals_path", type=click.Path(path_type=Path), default=None,
              help=f"Path to deals YAML (default: {DEFAULT_DEALS_PATH}).")
@click.option("--out", type=click.Path(path_type=Path), default=None,
              help="Write brief to this path; default stdout.")
def brief(days: int, deals_path: Path | None, out: Path | None) -> None:
    """Print the Monday brief: all deals, stall flags, suggested actions."""
    states = collect(deals_path=deals_path, days_back=days)
    text = monday_brief(states)
    if out:
        out.write_text(text)
        click.echo(f"wrote {out}")
    else:
        click.echo(text)


@main.command()
@click.argument("deal_id")
@click.option("--days", default=60, show_default=True, help="Lookback window for signals.")
@click.option("--draft/--no-draft", default=False, help="Also generate a next-touch draft.")
@click.option("--deals", "deals_path", type=click.Path(path_type=Path), default=None)
@click.option("--voice", "voice_path", type=click.Path(path_type=Path), default=None,
              help=f"Voice samples file (default: {DEFAULT_VOICE_PATH}).")
def card(deal_id: str, days: int, draft: bool, deals_path: Path | None, voice_path: Path | None) -> None:
    """Print a single deal's card: state, flags, recent activity, optional draft."""
    states = collect(deals_path=deals_path, days_back=days)
    state = next((s for s in states if s.deal.id == deal_id), None)
    if state is None:
        click.echo(f"no deal with id {deal_id!r}", err=True)
        sys.exit(1)

    drafted = None
    if draft:
        from .draft import draft_next_touch
        voice = load_voice(voice_path) if voice_path else load_voice()
        try:
            drafted = draft_next_touch(state, voice)
        except Exception as e:
            click.echo(f"[warn] drafter failed: {e}", err=True)

    click.echo(deal_card(state, drafted))


@main.command("draft")
@click.argument("deal_id")
@click.option("--days", default=60, show_default=True)
@click.option("--deals", "deals_path", type=click.Path(path_type=Path), default=None)
@click.option("--voice", "voice_path", type=click.Path(path_type=Path), default=None)
def draft_cmd(deal_id: str, days: int, deals_path: Path | None, voice_path: Path | None) -> None:
    """Just emit the next-touch draft for a single deal."""
    from .draft import draft_next_touch

    states = collect(deals_path=deals_path, days_back=days)
    state = next((s for s in states if s.deal.id == deal_id), None)
    if state is None:
        click.echo(f"no deal with id {deal_id!r}", err=True)
        sys.exit(1)

    voice = load_voice(voice_path) if voice_path else load_voice()
    d = draft_next_touch(state, voice)
    click.echo(f"Subject: {d.subject}\n")
    click.echo(d.body)


@main.command("list")
@click.option("--deals", "deals_path", type=click.Path(path_type=Path), default=None)
def list_cmd(deals_path: Path | None) -> None:
    """List configured deals."""
    from .config import load_deals
    for d in (load_deals(deals_path) if deals_path else load_deals()):
        click.echo(f"  {d.id:18s}  {d.name:24s}  {d.stage}")


if __name__ == "__main__":
    main()
