"""Markdown formatters: Monday brief (all deals) and on-demand deal card."""

from __future__ import annotations

from datetime import datetime, timezone

from .models import DealState, Draft


def monday_brief(states: list[DealState], now: datetime | None = None) -> str:
    now = now or datetime.now(timezone.utc)
    stalled = [s for s in states if s.is_stalled]
    moving = [s for s in states if not s.is_stalled]

    # Most-stalled first by oldest last_touch
    stalled.sort(key=lambda s: s.last_touch or datetime.min.replace(tzinfo=timezone.utc))

    out: list[str] = [
        f"# Monday brief — {now:%Y-%m-%d}",
        "",
        f"**{len(states)} active deals · {len(stalled)} flagged · {len(moving)} on track**",
        "",
    ]

    if stalled:
        out += ["## Stalled / needs attention", ""]
        for s in stalled:
            out += _summary_block(s, now)
            out.append("")

    if moving:
        out += ["## Moving", ""]
        for s in moving:
            out += _summary_block(s, now)
            out.append("")

    out += ["## Suggested actions this week", ""]
    for s in stalled[:5]:
        out.append(f"- **{s.deal.name}** — {_action_for(s)}")
    if not stalled:
        out.append("- All deals advanced in the last cycle. Hold the line.")

    return "\n".join(out).rstrip() + "\n"


def deal_card(state: DealState, draft: Draft | None = None, now: datetime | None = None) -> str:
    now = now or datetime.now(timezone.utc)
    d = state.deal

    out: list[str] = [
        f"# {d.name} ({d.counterparty})",
        "",
        f"**Stage:** {d.stage}  ·  **Last touch:** {_fmt(state.last_touch, now)}",
        "",
        "## State",
        f"- Last outbound: {_fmt(state.last_outbound, now)}",
        f"- Last inbound: {_fmt(state.last_inbound, now)}",
        f"- Last meeting: {_fmt(state.last_meeting, now)}",
        f"- Last doc edit: {_fmt(state.last_drive_edit, now)}",
        f"- Next meeting: {_fmt(state.next_meeting, now)}",
        "",
    ]

    if state.flags:
        out += ["## Flags"]
        for f in state.flags:
            out.append(f"- {f}")
        out.append("")

    recent = state.signals[:8]
    if recent:
        out += ["## Recent activity"]
        for s in recent:
            who = s.counterparty or "(unknown)"
            out.append(f"- `{s.when:%Y-%m-%d}` **{s.channel}** — {who}: {s.subject or s.summary}")
        out.append("")

    if draft is not None:
        out += [
            "## Draft next touch",
            "",
            f"**Subject:** {draft.subject}",
            "",
            "```",
            draft.body,
            "```",
            "",
        ]

    return "\n".join(out).rstrip() + "\n"


def _summary_block(state: DealState, now: datetime) -> list[str]:
    d = state.deal
    last = _fmt(state.last_touch, now)
    head = f"### {d.name}  · {d.stage}  · last touch {last}"
    lines = [head]
    if state.flags:
        for f in state.flags:
            lines.append(f"- ⚠ {f}")
    if state.next_meeting:
        lines.append(f"- 📅 next meeting {_fmt(state.next_meeting, now)}")
    return lines


def _action_for(state: DealState) -> str:
    """One-line, opinionated suggestion based on which flags fired."""
    flags = state.flags
    if any("no outbound" in f for f in flags):
        return "send a next-touch (use `dealwatch card --draft`)"
    if any("no reply" in f or "no inbound" in f for f in flags):
        return f"nudge {state.deal.counterparty} — they've gone quiet"
    if any("no meeting" in f for f in flags):
        return "propose three concrete times for a working session"
    return "review thread and decide"


def _fmt(dt: datetime | None, now: datetime) -> str:
    if dt is None:
        return "—"
    if dt <= now:
        return f"{dt:%Y-%m-%d} ({(now - dt).days}d ago)"
    return f"{dt:%Y-%m-%d} (in {(dt - now).days}d)"
