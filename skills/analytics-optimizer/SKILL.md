---
name: analytics-optimizer
description: >-
  Use when the owner asks how the job search is performing (response rate,
  which sources, ATS or CV versions get replies, interview conversion), for the
  per-company pre-flight in each auto-apply round, and weekly for the digest's
  analytics block. Read-only on the tracker.
license: MIT
metadata:
  version: "2.0"
  bot: career-pilot
---

# Job-search analytics

Helper files:

- `skills/analytics-optimizer/tracker_adapter.py` turns the owner's tracker into a strict
  table (Company | Role | Applied | Status | Source | Resume | Updated). It reads
  the strict example tracker or a free-form running log, and never edits the tracker.
- `scripts/analytics_engine.py` computes metrics from that table: previous-period
  trend, ATS acknowledgements not counted as replies, a cumulative funnel, rates over
  mature applications only, sample-size gates and `--dry-run`.
- `skills/analytics-optimizer/company_check.py` runs the per-company pre-flight: the
  owner's cap, excluded companies (current employer) and the recent-rejection warning.

Python: if PyYAML is missing, create a venv (`python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`).

## Inputs

- Tracker: `local/tracker.md` (the source of truth). Status comes only from the
  confirmation page or an email.
- Work folder: `local/jobs/analytics/` (create if missing). Never write into the tracker's folder.
- Optional `--resume-versions versions.json` (`[["2026-01-01","cv-v1"],["2026-02-10","cv-v2"]]`)
  so the Resume column reflects which CV was live on each date.

## Run

1. `python skills/analytics-optimizer/tracker_adapter.py local/tracker.md --out local/jobs/analytics/tracker_normalized.md`.
   Check that the stderr count matches the tracker's total submitted (±1 for same-round
   edits). If not, report the gap instead of trusting the numbers.
2. `python scripts/analytics_engine.py --local-dir local/jobs/analytics --tracker local/jobs/analytics/tracker_normalized.md --window-days 30 --min-age-days 14 --min-sample 20`.
   Add `--dry-run` when the owner only asked a question.
3. Pass on only what the data supports:
   - While fewer than 20 applications are older than 14 days, say "too early to judge"
     and give counts only: submitted, replies, rejections, assessments, interviews.
   - Recommend stop, retire or increase for a source or CV version only once it has 20+
     mature applications (the engine enforces this).
   - Never turn analytics into actions. Changing criteria, dropping a source, switching CV
     or raising volume needs the owner's yes; put it in the report as a suggestion.
4. Weekly, or when asked: add a 3-line block to the digest: response rate with trend and
   mature sample size, top source or ATS by replies, and the pipeline (assessments and
   interviews pending, due dates in the owner's time zone).

## Per-company pre-flight (used by the auto-apply round)

`python skills/analytics-optimizer/company_check.py "<Company>" --cap 3 --exclude "<Current employer>"`
gives BLOCK, WARN or OK. Excluded names can also live in `local/excluded_companies.txt`.

- BLOCK: an excluded company (current employer) or the owner's per-company cap reached.
- WARN: one below the cap; a rejection there in the last 180 days (skip similar roles);
  or 3+ applications with no reply after 21 days (information only, not a blacklist).
- It counts submitted applications only; add roles handed to the owner by hand.
- Do not adopt stricter caps (per quarter, per year, cooldowns, auto-blacklists) without
  the owner's yes.

## Benchmarks (cite, don't over-apply)

- About 1 interview per 6 applications and a 37% offer chance after an interview: US BLS
  CPS supplement 2018, unemployed US jobseekers. Not a target for senior roles applied to
  from abroad with sponsorship.
- Referred candidates: about 40% reach interview (Ashby Talent Trends, May 2025).
- No reliable public benchmark exists for best day of week; treat it as noise below 20
  applications per day.

## Never

- Never edit the tracker from this skill, message anyone, or open assessment links.
- Never put salary figures, passwords or account details in reports.
