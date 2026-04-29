"""Generate next-touch messages in your voice using Claude."""

from __future__ import annotations

import os
from datetime import datetime, timezone

import anthropic

from .models import DealState, Draft, Signal

MODEL = os.environ.get("DEALWATCH_MODEL", "claude-opus-4-7")

SYSTEM_PROMPT = """You draft outbound deal emails in the principal's voice.

Hard rules:
- Plain text only. No markdown, no bullets, no emojis.
- One ask per email. Concrete, dated, and easy to say yes/no to.
- 3–8 sentences total, including sign-off.
- No "I hope this finds you well" / "circling back" / "just wanted to" filler.
- Reference specific recent context from the thread; do not summarize what they
  already know.
- Match the tone, sentence rhythm, and sign-off style in the VOICE SAMPLES
  block below.

You will be given a deal's recent activity. Your job is to write the single
next email the principal should send to unstick or advance the deal.

Output format: emit JSON only, with this shape:
{"subject": "...", "body": "..."}
The body is the full email text including sign-off. No leading/trailing prose
outside the JSON object.
"""


def draft_next_touch(state: DealState, voice: str, *, client: anthropic.Anthropic | None = None) -> Draft:
    """Returns a Draft for the deal. Caches voice samples across calls (5-min TTL)."""
    client = client or anthropic.Anthropic()
    deal_block = _format_deal(state)

    response = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        thinking={"type": "adaptive"},
        output_config={
            "format": {
                "type": "json_schema",
                "schema": {
                    "type": "object",
                    "properties": {
                        "subject": {"type": "string"},
                        "body": {"type": "string"},
                    },
                    "required": ["subject", "body"],
                    "additionalProperties": False,
                },
            }
        },
        system=[
            {"type": "text", "text": SYSTEM_PROMPT},
            {
                "type": "text",
                "text": f"VOICE SAMPLES\n=============\n{voice or '(none provided)'}",
                "cache_control": {"type": "ephemeral"},
            },
        ],
        messages=[{"role": "user", "content": deal_block}],
    )

    text = next((b.text for b in response.content if b.type == "text"), "")
    return _parse(text)


def _parse(text: str) -> Draft:
    import json

    try:
        obj = json.loads(text)
        return Draft(subject=obj["subject"], body=obj["body"])
    except (json.JSONDecodeError, KeyError) as e:
        raise ValueError(f"Drafter returned malformed JSON: {text[:200]!r}") from e


def _format_deal(state: DealState) -> str:
    deal = state.deal
    lines = [
        f"Deal: {deal.name}",
        f"Counterparty: {deal.counterparty}",
        f"Stage: {deal.stage}",
        "",
        "Stall flags:" if state.flags else "No stall flags.",
    ]
    for f in state.flags:
        lines.append(f"  - {f}")

    lines += ["", "Last activity:"]
    lines.append(f"  last outbound: {_fmt(state.last_outbound)}")
    lines.append(f"  last inbound:  {_fmt(state.last_inbound)}")
    lines.append(f"  last meeting:  {_fmt(state.last_meeting)}")
    lines.append(f"  last doc edit: {_fmt(state.last_drive_edit)}")
    lines.append(f"  next meeting:  {_fmt(state.next_meeting)}")

    recent = _recent_threads(state.signals, limit=8)
    if recent:
        lines += ["", "Recent thread (newest first):"]
        for s in recent:
            who = s.counterparty or "(unknown)"
            lines.append(f"  [{s.channel} @ {s.when:%Y-%m-%d}] {who}: {s.subject}")
            if s.snippet:
                lines.append(f"      {s.snippet}")

    lines += ["", "Write the next email."]
    return "\n".join(lines)


def _recent_threads(signals: list[Signal], limit: int) -> list[Signal]:
    return [s for s in signals if s.channel in ("email_in", "email_out", "meeting")][:limit]


def _fmt(dt: datetime | None) -> str:
    if dt is None:
        return "—"
    now = datetime.now(timezone.utc)
    delta_days = (now - dt).days if dt <= now else -((dt - now).days)
    suffix = f"{delta_days}d ago" if delta_days >= 0 else f"in {-delta_days}d"
    return f"{dt:%Y-%m-%d} ({suffix})"
