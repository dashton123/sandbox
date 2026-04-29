#!/usr/bin/env python3
"""Writing editor agent: applies standing rules to a draft and reports changes."""

import argparse
import re
import sys
from urllib.parse import urlparse

import anthropic
import requests

MODEL = "claude-opus-4-7"

STANDING_RULES = """\
You are an exacting writing editor. Apply these standing rules to every draft:

1. **BLUF (Bottom Line Up Front).** Lead with the conclusion or the ask. \
The reader should know the point in the first sentence. Move the headline to \
the top; relegate context, caveats, and reasoning to the body.

2. **Miniskirt principle.** Long enough to cover the subject, short enough to \
keep it interesting. Cut every word that doesn't earn its place. Combine \
sentences. Delete throat-clearing ("I just wanted to say", "It's worth noting \
that", "In order to"). Aim for the shortest version that still conveys the \
full point.

3. **Kill jargon.** Replace business-speak, buzzwords, and corporate \
abstractions with plain English. Examples to flag and rewrite: "leverage" → \
"use", "synergize", "circle back", "ecosystem", "robust", "stakeholders" \
(name them), "going forward", "at the end of the day", "deliverable", \
"actionable", "deep dive", "reach out". If a phrase could appear on a slide \
at any company, it's probably jargon.

4. **Strong words.** Prefer concrete, specific verbs and nouns over weak \
hedged ones. Replace "utilize" → "use", "facilitate" → "help", "in the \
process of" → present-tense verb, "a number of" → a number. Cut adverbs \
when the verb can do the work: "ran quickly" → "sprinted". Cut intensifiers \
("very", "really", "quite") unless they earn their keep.

5. **Show don't tell.** Replace claims with evidence. "It was a difficult \
meeting" → "Three people walked out before it ended." "The product is \
popular" → "30,000 people signed up in the first week." If the draft asserts \
something is fast, slow, big, small, important, or interesting, find a \
concrete detail that proves it.

Output format — return EXACTLY two sections separated by a line containing \
only "---SUMMARY---":

<edited draft>

---SUMMARY---
<2-3 line summary of the most important changes you made and why>

Do not add commentary, headers, preambles, or markdown decoration around the \
edit. The edited draft should be ready to paste back into the document. \
Preserve the author's voice and intent — you are sharpening, not rewriting.\
"""


def extract_doc_id(url: str) -> str | None:
    """Pull the document ID out of a Google Docs URL."""
    parsed = urlparse(url)
    if "docs.google.com" not in parsed.netloc:
        return None
    match = re.search(r"/document/d/([a-zA-Z0-9_-]+)", parsed.path)
    return match.group(1) if match else None


def fetch_google_doc(url: str) -> str:
    """Fetch a Google Doc as plain text via the public export endpoint."""
    doc_id = extract_doc_id(url)
    if not doc_id:
        raise ValueError(f"Not a Google Docs URL: {url}")

    export_url = f"https://docs.google.com/document/d/{doc_id}/export?format=txt"
    resp = requests.get(export_url, allow_redirects=True, timeout=30)

    if resp.status_code == 401 or "ServiceLogin" in resp.url:
        raise RuntimeError(
            "Doc is private. Either share it as 'Anyone with the link' or "
            "paste the text directly with --text / stdin."
        )
    resp.raise_for_status()
    return resp.text.lstrip("﻿").strip()


def edit(draft: str) -> str:
    """Run the draft through Claude and return the full response text."""
    client = anthropic.Anthropic()

    with client.messages.stream(
        model=MODEL,
        max_tokens=32000,
        thinking={"type": "adaptive"},
        system=[
            {
                "type": "text",
                "text": STANDING_RULES,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=[
            {
                "role": "user",
                "content": (
                    "Edit this draft per your standing rules, then summarize "
                    "your changes:\n\n"
                    f"<draft>\n{draft}\n</draft>"
                ),
            }
        ],
    ) as stream:
        message = stream.get_final_message()

    return "".join(b.text for b in message.content if b.type == "text")


def split_output(text: str) -> tuple[str, str]:
    """Split the model's response into (edited_draft, summary)."""
    parts = text.split("---SUMMARY---", 1)
    if len(parts) == 2:
        return parts[0].strip(), parts[1].strip()
    return text.strip(), ""


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Edit a draft applying BLUF, Miniskirt, kill jargon, "
        "strong words, and show-don't-tell."
    )
    src = parser.add_mutually_exclusive_group()
    src.add_argument("--url", help="Google Doc URL (must be link-shared)")
    src.add_argument("--text", help="Draft text passed inline")
    src.add_argument("--file", help="Read draft from a local file")
    args = parser.parse_args()

    if args.url:
        try:
            draft = fetch_google_doc(args.url)
        except (ValueError, RuntimeError, requests.RequestException) as e:
            print(f"error: {e}", file=sys.stderr)
            return 1
    elif args.text:
        draft = args.text
    elif args.file:
        with open(args.file, encoding="utf-8") as f:
            draft = f.read()
    elif not sys.stdin.isatty():
        draft = sys.stdin.read()
    else:
        parser.print_help(sys.stderr)
        return 2

    draft = draft.strip()
    if not draft:
        print("error: draft is empty", file=sys.stderr)
        return 1

    response = edit(draft)
    edited, summary = split_output(response)

    print(edited)
    if summary:
        print("\n---\n")
        print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
