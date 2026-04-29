# dealwatch

Deal pipeline watcher. Reads Gmail, Drive, and Calendar, tracks state on every
active deal, flags what's stalled, and drafts next-touch messages in your voice.

Built around two outputs:

- **Monday brief** — one Markdown digest of every deal, with stall flags and
  suggested actions.
- **Deal cards** — one deal at a time, with optional next-touch draft.

## Active deals (default)

Apollo · QXO Phase 2 · Mubadala · Core Specialty · PureHealth · HUMAIN

Edit `deals.yaml` to add, remove, or tune per-deal stall thresholds.

## Install

```bash
pip install -e .[dev]
cp .env.example .env  # then fill in
```

You'll need:

1. **Anthropic API key** — `ANTHROPIC_API_KEY`. Used by the drafter.
2. **Google OAuth client** (Desktop app type). Download the JSON from Google
   Cloud Console and point `GOOGLE_CLIENT_SECRETS` at it. First run pops a
   browser for consent and caches the token at `GOOGLE_TOKEN_PATH`.
3. **Your work email** — `DEALWATCH_USER_EMAIL`. Used to classify outbound
   vs inbound.

Required Google API scopes:

- `gmail.readonly`
- `drive.metadata.readonly`
- `calendar.readonly`

Enable Gmail, Drive, and Calendar APIs on the project before first run.

## Use

```bash
dealwatch list                          # configured deals
dealwatch brief                         # Monday brief to stdout
dealwatch brief --out brief.md          # write to file
dealwatch card apollo                   # deal card, no draft
dealwatch card apollo --draft           # deal card + drafted next-touch
dealwatch draft apollo                  # just the draft
```

Common knobs:

- `--days N` — lookback window for signals (default 30 for brief, 60 for card).
- `--deals path/to/deals.yaml` — alternate deal config.
- `--voice path/to/voice.md` — alternate voice samples.

## How it works

1. **Connectors** (`dealwatcher/connectors/`) pull recent signals per deal:
   - Gmail: messages matching deal keywords or contacts in the lookback window.
     Outbound vs inbound is decided by comparing `From:` against your address.
   - Drive: files modified in the window matching the per-deal `drive_query`
     (or keywords as fallback).
   - Calendar: past meetings in the window plus upcoming meetings out 60 days,
     attributed by keyword/attendee match.
   - Cache (`.dealwatch_cache.json`): JSON-shaped signals you can hand-feed for
     tests or offline runs.

2. **State** (`state.py`) reduces signals into a `DealState` per deal:
   `last_outbound`, `last_inbound`, `last_meeting`, `last_drive_edit`,
   `next_meeting`, plus stall flags. Thresholds default to:
   - no outbound > 7 days
   - no reply from counterparty > 14 days
   - no meeting and nothing scheduled > 28 days

   Override per-deal in `deals.yaml`.

3. **Drafter** (`draft.py`) calls Claude with your `voice.md` samples cached
   via prompt caching, the deal's recent thread, and stall flags. Returns
   `{subject, body}` JSON via `output_config.format`. Default model is
   `claude-opus-4-7`; override with `DEALWATCH_MODEL`.

4. **Formatters** (`brief.py`) render the Monday brief and per-deal card as
   plain Markdown.

## Voice samples

Drop 5–15 representative outbound emails into `voice.md` as fenced blocks. The
more recent and varied, the better the drafts will track your actual voice.
Tone notes at the top of the file are injected as system-prompt guidance.

## Layout

```
dealwatcher/
  models.py         # Deal, Signal, DealState, StallThresholds
  config.py         # load deals.yaml + voice.md
  connectors/
    gmail.py
    drive.py
    calendar.py
    cache.py        # offline / test JSON source
    _google.py      # shared OAuth + service builder
  state.py          # signal → DealState reducer + flag rules
  draft.py          # Claude-backed next-touch drafter
  brief.py          # Monday-brief and deal-card formatters
  pipeline.py       # connectors → states orchestrator
  cli.py            # `dealwatch` entry point
deals.yaml          # active deal registry
voice.md            # voice samples + tone notes
tests/
```

## Testing

```bash
pytest
```

Tests cover state aggregation, stall thresholds, brief formatting, the cache
connector, and config loading. The Google connectors are exercised manually
since they need real OAuth.

## Troubleshooting

- **"connector gmail failed: ..."** — `GOOGLE_CLIENT_SECRETS` isn't set, the
  OAuth scopes don't match, or the token has been revoked. Delete
  `secrets/google_token.json` and re-run to re-consent.
- **Empty signals everywhere** — check your `keywords` in `deals.yaml`. The
  Gmail query is a strict OR over keywords + contacts; if neither is set, the
  deal is skipped.
- **Drafter "malformed JSON"** — usually a model refusal; check
  `response.stop_reason` if you call `draft_next_touch` directly. Most often
  fixed by adding more / better voice samples.
