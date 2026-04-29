# Investor update drafter — Monthly

Pulls ARR, deal movement, new hires, and key wins from connected systems, then drafts the monthly update in your voice. You edit, you send. No weekend writing block.

## Install

```bash
pip install -e .
export ANTHROPIC_API_KEY=sk-ant-...
```

## Use

```bash
# Draft last month (default), streaming to stdout
investor-update draft

# Specific month, written to a file
investor-update draft --year 2026 --month 4 --out drafts/april.md

# Pass through extra context
investor-update draft --context "Mention the board meeting on the 15th and the new design partner."

# Sanity-check the data without calling the LLM
investor-update snapshot
```

## Calibrating to your voice

Drop past investor updates (or anything you've written that sounds like you) as `.md`/`.txt` files in `voice_samples/`. The drafter loads them all into the system prompt and matches the cadence, vocabulary, and candor.

Voice samples are sent under a prompt-cache breakpoint, so iterating on the same month within ~5 minutes is essentially free for the samples portion.

## Connecting real data

The default install ships with mock connectors so you can dry-run end-to-end without any third-party API keys. Each data source has a `Protocol` in `src/investor_update/connectors/base.py`; implement the protocol and pass your connector into `collect_snapshot()` (or wire it in `cli.py`):

| Source | Protocol | Typical backends |
|---|---|---|
| ARR | `ARRConnector` | Stripe, MRR/ARR cubes, HubSpot deals |
| Deals | `DealConnector` | HubSpot, Salesforce, Attio |
| Hires | `HireConnector` | BambooHR, Rippling, Gusto |
| Wins | `WinConnector` | Slack `#wins`, Linear releases, manual |

A real `StripeARRConnector` is one short class — fetch active subscriptions for the period, sum MRR × 12, diff against the prior month for new/expansion/churn.

## Architecture

```
connectors/  → fetch raw data per source
aggregator   → assemble a MonthlySnapshot
drafter      → format snapshot + voice samples → Claude → markdown draft
cli          → glue
```

The drafter uses Claude Opus 4.7 with adaptive thinking. The volatile snapshot is the user message; the stable instructions and voice samples are cached.
