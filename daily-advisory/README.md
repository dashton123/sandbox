# Brain Co. Daily Advisory Council — cron job

Runs the advisory council prompt every morning at **5:00 AM America/New_York**
(handles EST/EDT automatically) and writes the panel's output to
`output/YYYY-MM-DD.md`.

## Files

- `prompt.md` — the council prompt with `{{DATE}}` and `{{FOCUS}}` placeholders.
- `run.sh` — fills in the placeholders and pipes the prompt to the `claude` CLI.
- `crontab` — reference crontab entry, pinned to `CRON_TZ=America/New_York`.
- `install.sh` — installs the entry into the current user's crontab (idempotent).

## Install

```bash
./daily-advisory/install.sh
```

That writes a `CRON_TZ=America/New_York` line plus:

```
0 5 * * * /abs/path/daily-advisory/run.sh >> /abs/path/daily-advisory/run.log 2>&1 # brain-co-daily-advisory
```

Re-running `install.sh` replaces the existing entry, so it's safe to update
the path or schedule.

## Run manually

```bash
./daily-advisory/run.sh                  # focus = "open"
./daily-advisory/run.sh "HUMAIN close"   # override the focus area
FOCUS="GovCo CEO hire" ./daily-advisory/run.sh
```

## Requirements

- The [`claude` CLI](https://claude.ai/code) on the cron user's `PATH`,
  authenticated as Dan (or whoever should own the output).
- Cron daemon that supports `CRON_TZ` (Vixie cron, cronie — i.e. all common
  Linux distros). On macOS use `launchd` instead, or run cron under Docker.
- A shell with `TZ=America/New_York` available (standard on Linux/macOS).

## Output

- Daily report: `daily-advisory/output/YYYY-MM-DD.md`
- Run log: `daily-advisory/run.log`

## Changing the focus area on a schedule

The default focus is `open`. To rotate focus by weekday, edit the cron line, e.g.:

```
0 5 * * 1 /abs/path/run.sh "HUMAIN close"      # Mondays
0 5 * * 3 /abs/path/run.sh "GovCo CEO hire"    # Wednesdays
0 5 * * 0,2,4-6 /abs/path/run.sh               # other days, focus=open
```
