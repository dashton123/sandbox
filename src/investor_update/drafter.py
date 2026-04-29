import os
from pathlib import Path

from investor_update.models import MonthlySnapshot


MODEL = "claude-opus-4-7"

SYSTEM_INSTRUCTIONS = """You are drafting a monthly investor update on behalf of a founder.

Hard rules:
- Match the founder's voice exactly. Cadence, sentence length, vocabulary, level of \
candor — all of it should feel like the founder wrote it themselves.
- Be specific. Numbers, names, deal sizes, dates. No generic SaaS prose.
- Be honest about misses. If something slipped or a deal was lost, say so plainly.
- Keep it skimmable. Investors read fast.

Format:
1. Subject line (one line)
2. TL;DR (2-3 bullets max)
3. Numbers (ARR, net new ARR, growth %, anything else load-bearing)
4. Deals (closed, late-stage, lost — with names and amounts)
5. Team (new hires by name and role)
6. Wins / shipped
7. Asks (leave a placeholder if there's nothing obvious — the founder will fill it in)

Output the draft as plain markdown. No preamble, no postscript, no "here's your draft" \
framing — start at the subject line."""


def _format_snapshot(snap: MonthlySnapshot) -> str:
    arr = snap.arr
    lines: list[str] = [f"PERIOD: {snap.period_label}", "", "ARR:"]
    lines.append(f"  Current ARR: ${arr.current_arr:,.0f}")
    lines.append(f"  Prior month ARR: ${arr.prior_month_arr:,.0f}")
    lines.append(f"  Net new ARR: ${arr.net_new_arr:,.0f}")
    lines.append(f"  Growth: {arr.growth_pct:+.1f}%")
    lines.append(f"  New ARR: ${arr.new_arr:,.0f}")
    lines.append(f"  Expansion ARR: ${arr.expansion_arr:,.0f}")
    lines.append(f"  Churned ARR: ${arr.churned_arr:,.0f}")

    d = snap.deals
    lines += ["", "DEALS:"]
    lines.append("  Closed Won:")
    for deal in d.closed_won:
        note = f" — {deal.note}" if deal.note else ""
        lines.append(f"    - {deal.name}: ${deal.arr:,.0f}{note}")
    lines.append("  Late stage / advancing:")
    for deal in d.advanced_to_late_stage:
        note = f" — {deal.note}" if deal.note else ""
        lines.append(f"    - {deal.name} ({deal.stage}): ${deal.arr:,.0f}{note}")
    lines.append("  Closed Lost:")
    for deal in d.closed_lost:
        note = f" — {deal.note}" if deal.note else ""
        lines.append(f"    - {deal.name}: ${deal.arr:,.0f}{note}")
    lines.append("  New pipeline:")
    for deal in d.new_pipeline:
        note = f" — {deal.note}" if deal.note else ""
        lines.append(f"    - {deal.name} ({deal.stage}): ${deal.arr:,.0f}{note}")

    lines += ["", "NEW HIRES:"]
    for h in snap.hires:
        lines.append(f"  - {h.name} — {h.role} ({h.team}), started {h.start_date.isoformat()}")

    lines += ["", "WINS / SHIPPED:"]
    for w in snap.wins:
        detail = f" — {w.detail}" if w.detail else ""
        lines.append(f"  - {w.headline}{detail}")

    return "\n".join(lines)


def _voice_block(voice_samples: list[str]) -> str:
    if not voice_samples:
        return (
            "No voice samples were provided. Default to a direct, candid, founder-y "
            "tone — short paragraphs, plain English, willing to call out misses."
        )
    parts = [
        "The following are previous updates and writing samples from the founder. "
        "Match this voice exactly when drafting.",
        "",
    ]
    for i, sample in enumerate(voice_samples, 1):
        parts.append(f"--- VOICE SAMPLE {i} ---")
        parts.append(sample.strip())
        parts.append("")
    return "\n".join(parts)


def load_voice_samples(directory: Path) -> list[str]:
    if not directory.exists():
        return []
    samples = []
    for path in sorted(directory.glob("*.md")):
        samples.append(path.read_text(encoding="utf-8"))
    for path in sorted(directory.glob("*.txt")):
        samples.append(path.read_text(encoding="utf-8"))
    return samples


def draft_update(
    snapshot: MonthlySnapshot,
    voice_samples: list[str],
    *,
    extra_context: str = "",
    stream: bool = True,
    api_key: str | None = None,
) -> str:
    import anthropic

    client = anthropic.Anthropic(api_key=api_key or os.environ.get("ANTHROPIC_API_KEY"))

    system = [
        {"type": "text", "text": SYSTEM_INSTRUCTIONS},
        # Voice samples are the largest stable block. Cache breakpoint goes here so
        # subsequent runs in the same window (e.g. iterating on the snapshot) get
        # cache reads instead of re-paying for the samples.
        {
            "type": "text",
            "text": _voice_block(voice_samples),
            "cache_control": {"type": "ephemeral"},
        },
    ]

    user_content = "Draft the monthly investor update from this snapshot:\n\n"
    user_content += _format_snapshot(snapshot)
    if extra_context.strip():
        user_content += "\n\nADDITIONAL CONTEXT FROM THE FOUNDER:\n" + extra_context.strip()

    kwargs = {
        "model": MODEL,
        "max_tokens": 4096,
        "thinking": {"type": "adaptive"},
        "system": system,
        "messages": [{"role": "user", "content": user_content}],
    }

    if stream:
        with client.messages.stream(**kwargs) as s:
            for text in s.text_stream:
                print(text, end="", flush=True)
            print()
            final = s.get_final_message()
    else:
        final = client.messages.create(**kwargs)

    return "".join(b.text for b in final.content if b.type == "text")
