# brief — Pre-meeting brief generator

Fires 30 min before every calendar block. For each meeting, pulls who the
person is, the last 3 threads, open asks, and produces 3 talking points.
Pays for itself on the Ginni / Eric / Elad cadences alone.

```
# Ginni Rometty — Ginni / weekly 1:1  ⭐
_Wed Apr 29, 15:00 · Zoom_

**Who.** Board chair at Example Capital <ginni.r@example.com> — Direct,
prefers numbers over narrative. Weekly cadence.

**Read first.** She wants the retention chart by Wed and is back-channeling
your VP Eng search. Lead with the chart status; ask for the fourth name.

**Talking points**
- Confirm retention chart will land Mon AM with cohort definitions she
  flagged on the 23rd.
- Ask for the fourth VP Eng name and her quick read on the existing two.
- Mention you'll incorporate "force multiplier" peer signal into the
  annual review framework she approved.

**Open asks**
- (you owe) Send updated retention chart (Q2 board prep) before Wed
- (you owe) Take call with the fourth VP Eng candidate she's sending
```

## What's in the box

- **Pluggable data sources.** Calendar / email-threads / contacts behind
  `Protocol` interfaces. Comes with a `fixture` backend that reads from
  JSON in `fixtures/` so the whole pipeline runs with just an Anthropic
  API key. Google sources stubbed out at `src/brief/sources/google.py`.
- **Claude Opus 4.7 + prompt caching.** Frozen system prompt is cached
  per session; deterministic JSON payload after the cache breakpoint
  means consecutive briefs hit the cache for ~90% off the input tokens.
- **JSON-schema constrained output.** `output_config.format` guarantees
  exactly three talking points and a parseable summary — no fragile
  string parsing.
- **Polling scheduler with SQLite dedupe.** Each event briefed once; lose
  the DB and you re-brief the next batch (safe failure mode).
- **VIP awareness.** Configurable VIP list (`BRIEF_VIPS=ginni,eric,elad`
  by default) flags high-priority counterparts.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

cp .env.example .env  # add your ANTHROPIC_API_KEY

# Generate briefs for every meeting in the next 30 min:
brief now

# Demo mode — see all 4 fixture briefs in one shot:
brief now --lead 1440 --reset

# Force-generate a specific event (ignores dedupe):
brief show evt_eric_001

# Run as a daemon:
brief watch --interval 60
```

Tests:

```bash
pytest tests/ -v
```

## Project layout

```
src/brief/
  config.py            # env-driven Settings
  models.py            # CalendarEvent, Person, Thread, OpenAsk, Brief
  sources/
    base.py            # CalendarSource / ThreadSource / ContactsSource Protocols
    fixture.py         # JSON-fixture backend (default)
    google.py          # Google Calendar/Gmail/Contacts (stubbed)
  llm.py               # Claude API wrapper, prompt caching, JSON schema
  brief.py             # BriefGenerator: source fetch -> LLM -> assemble
  delivery.py          # Markdown renderer
  state.py             # SQLite-backed dedupe
  scheduler.py         # T-lead lookahead loop
  cli.py               # `brief now | watch | show`

fixtures/
  calendar.json        # 5 events on 2026-04-29 (Ginni/Eric/Elad/Jane + an internal one to skip)
  threads.json         # Recent threads + open asks for each VIP
  contacts.json        # Profile data the calendar doesn't carry

tests/test_pipeline.py # End-to-end tests with a fake LLM
```

## Wiring up Google APIs

`src/brief/sources/google.py` has the three classes ready —
`GoogleCalendarSource`, `GmailThreadSource`, `GoogleContactsSource`.
Implement the `NotImplementedError` methods using the official Google
client libraries (`pip install ".[google]"`), then set
`BRIEF_SOURCE=google` in your env. The brief generator and scheduler
need no changes.

A few practical notes for that wiring:

- **Calendar.** `events.list` with `timeMin=now`, `timeMax=now+lead`,
  `singleEvents=True`, `orderBy=startTime`. Resolve attendees to
  `Person` objects via the contacts source.
- **Gmail.** For each counterpart, query `from:them OR to:them` with
  `messages.list`, group by `threadId`, fetch the most recent 3 thread
  headers + snippets. Open-asks detection can be as simple as Claude
  scanning the thread body for "could you", "let me know", "send me".
- **Contacts.** People API `people.get` with
  `personFields=names,organizations,biographies`. Cache locally — the
  data barely changes.

## Cost notes

With prompt caching, each brief is ~3K input tokens (mostly cached after
the first call), ~400 output tokens. A 5-meeting day is roughly $0.05
total at Opus 4.7 list pricing. The Ginni/Eric/Elad value claim doesn't
need much defending.
