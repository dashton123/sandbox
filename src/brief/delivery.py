"""Render a Brief to Markdown. Stdout for now; Slack/email are easy to bolt on."""

from __future__ import annotations

from brief.models import Brief


def render_markdown(brief: Brief) -> str:
    e = brief.event
    cp = brief.counterpart

    when = e.start.strftime("%a %b %d, %H:%M")
    header_name = cp.name or cp.email
    title_line = f"# {header_name} — {e.title}"
    if cp.is_vip:
        title_line += "  ⭐"

    lines = [
        title_line,
        f"_{when} · {e.location or 'no location'}_",
        "",
        f"**Who.** {_who_line(cp)}",
        "",
        f"**Read first.** {brief.summary}",
        "",
        "**Talking points**",
    ]
    for tp in brief.talking_points:
        lines.append(f"- {tp}")

    if brief.open_asks:
        lines += ["", "**Open asks**"]
        for a in brief.open_asks:
            owner = "you owe" if a.owed_by == "me" else "they owe"
            lines.append(f"- ({owner}) {a.description}")

    if brief.threads:
        lines += ["", "**Last 3 threads**"]
        for t in brief.threads:
            lines.append(
                f"- {t.last_message_at.strftime('%b %d')} — _{t.subject}_ — {t.snippet}"
            )

    return "\n".join(lines)


def _who_line(person) -> str:
    bits = []
    if person.title:
        bits.append(person.title)
    if person.company:
        bits.append(f"at {person.company}")
    bits.append(f"<{person.email}>")
    if person.notes:
        bits.append(f"— {person.notes}")
    return " ".join(bits)
