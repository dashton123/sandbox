import sys
from datetime import date
from pathlib import Path

import click

from investor_update.aggregator import collect_snapshot
from investor_update.connectors import (
    MockARRConnector,
    MockDealConnector,
    MockHireConnector,
    MockWinConnector,
)
from investor_update.drafter import draft_update, load_voice_samples


def _previous_month(today: date) -> tuple[int, int]:
    year, month = today.year, today.month - 1
    if month == 0:
        year, month = year - 1, 12
    return year, month


@click.group()
def main() -> None:
    """Monthly investor update drafter."""


@main.command()
@click.option("--year", type=int, default=None, help="Year to report on. Defaults to last month.")
@click.option("--month", type=int, default=None, help="Month (1-12). Defaults to last month.")
@click.option(
    "--voice-dir",
    type=click.Path(path_type=Path),
    default=Path("voice_samples"),
    help="Directory of past updates / writing samples (.md or .txt). Used to calibrate voice.",
)
@click.option(
    "--context",
    type=str,
    default="",
    help="Free-text context to pass through (e.g. 'mention the board meeting next week').",
)
@click.option(
    "--out",
    type=click.Path(path_type=Path),
    default=None,
    help="Write draft to this file in addition to stdout.",
)
@click.option("--no-stream", is_flag=True, help="Disable streaming output.")
def draft(
    year: int | None,
    month: int | None,
    voice_dir: Path,
    context: str,
    out: Path | None,
    no_stream: bool,
) -> None:
    """Pull data and draft the update."""
    if year is None or month is None:
        y, m = _previous_month(date.today())
        year = year or y
        month = month or m

    snapshot = collect_snapshot(
        year,
        month,
        arr=MockARRConnector(),
        deals=MockDealConnector(),
        hires=MockHireConnector(),
        wins=MockWinConnector(),
    )

    voice_samples = load_voice_samples(voice_dir)
    if not voice_samples:
        click.echo(
            f"[note] no voice samples found in {voice_dir}/ — drafting in a "
            "default founder voice. Drop past updates in there to calibrate.",
            err=True,
        )

    click.echo(f"[drafting {snapshot.period_label}…]\n", err=True)

    draft_text = draft_update(
        snapshot,
        voice_samples,
        extra_context=context,
        stream=not no_stream,
    )

    if out is not None:
        out.write_text(draft_text, encoding="utf-8")
        click.echo(f"\n[wrote draft to {out}]", err=True)


@main.command()
@click.option("--year", type=int, default=None)
@click.option("--month", type=int, default=None)
def snapshot(year: int | None, month: int | None) -> None:
    """Print the raw data snapshot without calling the LLM. Useful for debugging connectors."""
    from investor_update.drafter import _format_snapshot

    if year is None or month is None:
        y, m = _previous_month(date.today())
        year = year or y
        month = month or m

    snap = collect_snapshot(
        year,
        month,
        arr=MockARRConnector(),
        deals=MockDealConnector(),
        hires=MockHireConnector(),
        wins=MockWinConnector(),
    )
    click.echo(_format_snapshot(snap))


if __name__ == "__main__":
    main()
