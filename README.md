# Recruiting Funnel Analyzer

Ingests candidate stage data and interviewer scorecards, computes conversion at
each stage, pattern-matches scorecard feedback, and produces a focused
diagnostic for the onsite-to-offer leak.

## Layout

```
recruiting_funnel/
  stages.py     canonical pipeline stages
  ingest.py     CSV/JSON loaders, Candidate + Scorecard dataclasses
  funnel.py     conversion math (overall + per role)
  patterns.py   theme & emergent-term mining over scorecard feedback
  leak.py       onsite -> offer diagnostic (pass rate, interviewer
                calibration, recurring themes, mixed-signal review queue)
  report.py     plain-text rendering
  cli.py        `python -m recruiting_funnel ...`
data/           sample candidates.csv + scorecards.csv
tests/          unit tests (pure stdlib)
```

## Run it

```sh
python -m recruiting_funnel \
  --candidates data/candidates.csv \
  --scorecards data/scorecards.csv
```

`--mode funnel` prints just the funnel; `--mode leak` prints just the
onsite→offer diagnostic; `--mode all` (default) prints both.

## Input format

`candidates.csv` (one row per candidate):

| column          | values                                                       |
| --------------- | ------------------------------------------------------------ |
| candidate_id    | unique id                                                    |
| role            | free text                                                    |
| source          | referral / linkedin / inbound / recruiter / ...              |
| furthest_stage  | applied / recruiter_screen / phone_screen / technical_screen / onsite / offer / hired |
| outcome         | in_progress / rejected / withdrew / hired                    |

`scorecards.csv` (one row per interviewer per candidate):

| column         | values                                                        |
| -------------- | ------------------------------------------------------------- |
| candidate_id   | matches `candidates.candidate_id`                             |
| interviewer    | name or id                                                    |
| stage          | one of the stages above                                       |
| rating         | 1–4                                                           |
| recommendation | strong_no / no / lean_no / lean_yes / yes / strong_yes        |
| feedback       | free text                                                     |

JSON files (top-level array of objects with the same keys) work too.

## What the leak diagnostic surfaces

* **Onsite → offer pass rate**, overall and per role.
* **Interviewer calibration**: per-interviewer negative rate at onsite, with
  outliers flagged. A single interviewer with a 70%+ no rate is usually the
  fix point.
* **Themes** in negative onsite feedback: matched against a curated list of
  recruiting concerns (system_design_depth, problem_solving, seniority_concern,
  communication, …) plus emergent terms over-represented in negative vs
  positive feedback.
* **Mixed-signal review queue**: candidates with both yes and no votes at
  onsite. These are the highest-leverage cases — one strong veto is often
  killing otherwise viable offers.

## Tests

```sh
python -m unittest discover tests
```
