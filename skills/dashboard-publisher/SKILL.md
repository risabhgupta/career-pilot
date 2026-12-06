---
name: dashboard-publisher
description: >-
  Build and publish the static job-search dashboard (Overview, Upcoming,
  Applications, Insights, Action needed, Daily digest) from the tracker and
  state files, locally or to any GitHub Pages repository, with a privacy guard
  that refuses to publish personal data. Use when a round or digest finishes
  and the dashboard should refresh, when the owner asks for a dashboard or a
  link to see everything, or when setting up hosting for it.
license: MIT
metadata:
  version: "1.0"
  bot: career-pilot
---

# Dashboard publisher

The dashboard is a static site: `data.json` plus `index.html`, `app.js` and
CSS. A hash router gives six views, so it works on any Pages path:
`#/overview`, `#/upcoming`, `#/applications`, `#/insights`, `#/actions`, `#/digest`.
Every page is `noindex,nofollow`. A public Pages URL is still readable by anyone
who has the link, so only non-sensitive fields reach the page.

Setup, state files and deployment: `docs/dashboard.md`.

## Run

```bash
# local build, no network, no token
python scripts/publish_dashboard.py build --config local/dashboard.yaml --out out/dashboard

# build and push to the Pages repo named in the config (unchanged data commits nothing)
python scripts/publish_dashboard.py publish --config local/dashboard.yaml
```

Run it at the end of every auto-apply round and every digest run, including
rounds that submitted nothing, so statuses from email reach the page.

## What it reads

- `local/tracker.md`: the tracker table. Rows with a status of Needs owner, Backlog
  or Action needed are not applications and do not appear.
- `local/dashboard_state/upcoming.json`: interviews and assessments you add.
  Dates in tracker statuses (`Interview YYYY-MM-DD HH:MM`, `Assessment due
  YYYY-MM-DD`) are picked up too. Never invent a date or time.
- `local/dashboard_state/actions.json`: items waiting on the owner. An item with
  `resolve_regex` and `since` disappears once a matching application appears.
- `local/dashboard_state/overrides.json`: optional status fixes.
- `local/handoff.yaml`: open items become Action needed entries (title only; the
  queue's reasons are not copied).
- `local/inferred.yaml`: only the count of unconfirmed inferred answers.

## Privacy guard

The guard runs before anything is written. It stops on an email, a phone-like
number, an ID-number shape, ID words (passport, Aadhaar, SSN, DOB), a salary
figure, a secret or credential word, credit or criminal detail, a forbidden field
name, or any term in `deny_terms` / `local/pii_denylist.txt`.

When it stops, tell the owner which kind of data matched (not the data). Fix the
source (tracker, state file, config), then rerun. Never edit the guard or the
output to get past it. A company whose name trips a rule (for example one called
"Vault") can be listed under `allow` in the config by the owner.

## Hosting

Use a repository the owner already has with GitHub Pages on. The token needs
contents write on that repository only and lives in an environment variable
(`publish.token_env`). It is sent as an HTTP header and never written to a file,
the git config or the output. Do not use a broad personal token.
