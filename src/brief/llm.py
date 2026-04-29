"""Claude API wrapper for talking-point generation.

The system prompt is the same for every brief in a session, so we cache it.
The per-meeting payload is rendered after the cache breakpoint, deterministic
JSON inside, so cache hits accrue across consecutive briefs.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

import anthropic

from brief.models import Brief, CalendarEvent, OpenAsk, Person, Thread


SYSTEM_PROMPT = """You are a chief-of-staff briefing assistant. Given a calendar event,
the counterpart's profile, the most recent threads, and any open asks, produce
a JSON object with two fields:

  - summary: one or two sentences the meeting owner should read first.
              Calibrated to the relationship: terser for routine cadences,
              richer for high-stakes meetings.
  - talking_points: exactly three concrete talking points. Each must be
              specific to this person and grounded in the threads or open
              asks where possible. Prefer points that move work forward over
              generic small-talk.

Rules:
  - Output ONLY a single JSON object. No prose before or after.
  - If a thread or open ask exists, reference it by subject or description.
  - If you cannot ground a talking point in the inputs, mark it "(speculative)".
  - Keep each talking point under 25 words.
"""


@dataclass(frozen=True)
class LLMResult:
    summary: str
    talking_points: tuple[str, ...]
    cache_read_tokens: int
    cache_write_tokens: int


def _render_payload(
    event: CalendarEvent,
    counterpart: Person,
    threads: list[Thread],
    asks: list[OpenAsk],
) -> str:
    """Deterministic JSON for the user turn — sorted keys, ISO timestamps."""
    payload = {
        "meeting": {
            "title": event.title,
            "start": event.start.isoformat(),
            "end": event.end.isoformat(),
            "description": event.description,
            "location": event.location,
        },
        "counterpart": {
            "name": counterpart.name,
            "email": counterpart.email,
            "title": counterpart.title,
            "company": counterpart.company,
            "notes": counterpart.notes,
            "is_vip": counterpart.is_vip,
        },
        "recent_threads": [
            {
                "subject": t.subject,
                "snippet": t.snippet,
                "last_message_at": t.last_message_at.isoformat(),
                "direction": t.direction,
            }
            for t in threads
        ],
        "open_asks": [
            {
                "description": a.description,
                "owed_by": a.owed_by,
                "raised_at": a.raised_at.isoformat(),
            }
            for a in asks
        ],
    }
    return json.dumps(payload, sort_keys=True, indent=2)


class BriefLLM:
    def __init__(self, *, api_key: str, model: str = "claude-opus-4-7") -> None:
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model

    def draft(
        self,
        *,
        event: CalendarEvent,
        counterpart: Person,
        threads: list[Thread],
        asks: list[OpenAsk],
    ) -> LLMResult:
        payload = _render_payload(event, counterpart, threads, asks)

        response = self.client.messages.create(
            model=self.model,
            max_tokens=2048,
            system=[
                {
                    "type": "text",
                    "text": SYSTEM_PROMPT,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=[{"role": "user", "content": payload}],
            output_config={
                "format": {
                    "type": "json_schema",
                    "schema": {
                        "type": "object",
                        "properties": {
                            "summary": {"type": "string"},
                            "talking_points": {
                                "type": "array",
                                "items": {"type": "string"},
                                "minItems": 3,
                                "maxItems": 3,
                            },
                        },
                        "required": ["summary", "talking_points"],
                        "additionalProperties": False,
                    },
                }
            },
        )

        text = next(b.text for b in response.content if b.type == "text")
        data = json.loads(text)
        return LLMResult(
            summary=data["summary"],
            talking_points=tuple(data["talking_points"]),
            cache_read_tokens=response.usage.cache_read_input_tokens or 0,
            cache_write_tokens=response.usage.cache_creation_input_tokens or 0,
        )
