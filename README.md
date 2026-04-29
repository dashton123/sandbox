# Writing editor agent

A CLI that edits a draft against a fixed set of writing rules and reports
what it changed.

## Rules applied

- **BLUF** — bottom line up front
- **Miniskirt** — long enough to cover, short enough to keep interesting
- **Kill jargon** — plain English over corporate-speak
- **Strong words** — concrete verbs and nouns over hedged ones
- **Show, don't tell** — evidence over assertions

## Setup

```sh
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...
```

## Usage

```sh
# Pasted text via stdin
pbpaste | python editor.py

# Inline
python editor.py --text "We should leverage our synergies going forward."

# Local file
python editor.py --file draft.md

# Public Google Doc (must be link-shared as "Anyone with the link")
python editor.py --url 'https://docs.google.com/document/d/DOC_ID/edit'
```

Output is the edited draft followed by a `---` divider and a 2–3 line
summary of the most important changes.

## Notes

- Uses `claude-opus-4-7` with adaptive thinking and prompt-cached rules.
- Private Google Docs need OAuth and aren't supported — share as
  link-viewable or paste the text.
