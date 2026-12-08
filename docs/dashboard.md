# Job-search dashboard

A static, multi-tab page built from your tracker. It needs no server and no
database: `data.json` plus `index.html`, `app.js` and CSS. Host it on any
GitHub Pages repository, or open the built folder from disk (serve it with
`python -m http.server` so `fetch` works).

| Tab | Route | Shows |
|---|---|---|
| Overview | `#/overview` | Totals, applied today and this week, response rate, status mix, next up, what needs you |
| Upcoming | `#/upcoming` | Interviews and assessments by day in your time zone, then recently held |
| Applications | `#/applications` | Searchable, filterable, sortable table of every submitted application |
| Insights | `#/insights` | Per-day charts, country, city, source, funnel, response rate by source and country, companies near the cap (or the most applications when no cap is set) |
| Action needed | `#/actions` | Items waiting on you, by priority, with due times |
| Daily digest | `#/digest` | One section per day, newest first: submitted, replies, events |

Every page carries `noindex,nofollow`. A GitHub Pages site is public by URL, so
anyone with the link can read it. Only company names, role titles, locations,
sources, dates and statuses are published.

## Build and publish

```bash
cp bots/career-pilot/config_examples/dashboard.example.yaml local/dashboard.yaml
# edit timezone, publish.remote, publish.live_url

python scripts/publish_dashboard.py build   --config local/dashboard.yaml --out out/dashboard
python scripts/publish_dashboard.py publish --config local/dashboard.yaml --dry-run
python scripts/publish_dashboard.py publish --config local/dashboard.yaml
```

`publish` clones the Pages repository into `local/dashboard_repo/` (git-ignored),
resets the `publish.subdir` folder, writes the site there, commits only when the
data changed, pushes, and optionally polls `live_url` until the new data hash
appears. Reruns with unchanged data commit nothing, so it is safe in a
two-hourly routine.

### Deploying to any GitHub Pages repository

1. Pick or create a repository with Pages enabled (Settings, Pages, deploy from
   the branch in `publish.branch`).
2. Create a fine-grained personal access token limited to that one repository
   with Contents: read and write. Do not use a broad token.
3. Export it as the variable named by `publish.token_env` (default `GITHUB_TOKEN`)
   in the scheduler's environment. The script sends it as an HTTP header only. It
   is never written to a file, the git config or the output.
4. Set `publish.subdir` (for example `job-search`). The site is served at
   `https://OWNER.github.io/REPO/job-search/`.
5. Add the routine step (the shipped `auto-apply-every-2h` and `morning-digest`
   routines already refresh the dashboard when `refresh_dashboard` is true).

## Inputs

| File | Purpose |
|---|---|
| `local/tracker.md` | The tracker table. Rows with status Needs owner, Backlog or Action needed are not applications. Dates may be ISO or `D Mon YYYY`. Write a pipe inside a cell as `\|`. An unescaped pipe in the role title stays in that column, so the status does not shift. |
| `local/dashboard_state/upcoming.json` | Interviews and assessments you add. Shape: `config_examples/dashboard_upcoming.example.json`. |
| `local/dashboard_state/actions.json` | Action-needed items. `resolve_regex` plus `since` hide an item once a matching application appears. Shape: `config_examples/dashboard_actions.example.json`. |
| `local/dashboard_state/overrides.json` | Optional status fixes by regex. Shape: `config_examples/dashboard_overrides.example.json`. |
| `local/handoff.yaml` | Open owner-handoff items become Action-needed entries. Only the company, role and a fixed label are shown; the queue's own reason text is not copied. |
| `local/inferred.yaml` | A count of unconfirmed inferred answers, nothing more. |

Tracker statuses are read as: `Offer`, `Rejected`, `Withdrawn` or `Closed`,
`Assessment due YYYY-MM-DD`, `Interview YYYY-MM-DD HH:MM` (also `booked`),
`Interview invite`, `Acknowledged`, anything else submitted-like as
"Submitted, awaiting". Dates and times in a status become Upcoming events; a
date or time that is not written is never guessed. With `require_proof: true`
only rows whose Evidence has `confirm:` and `shot:` are counted.

Locations come from the Location cell, then the role title. If neither names a
known city or country, the row shows "Not stated".

`cap_per_company` in the dashboard config is the cap drawn on Insights. Set it
to null when there is no cap: the section is titled "Companies with the most
applications" and lists up to 12 companies with 3 or more submitted roles,
without a slots-left column. A number keeps the near-cap table (companies at
one under the cap or above) and the slots-left column.

## Privacy guard

Before anything is written the guard scans the finished data and refuses to
continue when it finds:

- an email address, a phone-like number, an ID-number shape (tax id, national id)
- words such as passport, Aadhaar, SSN, national insurance, date of birth
- a salary figure (currency plus digits, LPA, CTC, lakh, "salary")
- secret or credential words (password, token, vault, OTP) or token prefixes
- credit or criminal detail (CCJ, IVA, bankruptcy, conviction)
- a field named email, phone, salary, dob, password, token, address and similar
- any term in `deny_terms` or `local/pii_denylist.txt`: put your name, family
  names and employers there

The run exits with code 3 and prints the kind of match and a short context. Fix
the source file and rerun. If a company name legitimately trips a rule, list the
exact text under `allow` in your config. Do not weaken the guard to publish.

## Tests

`tests/unit/test_dashboard.py` covers tracker parsing, status and location
handling, event and action derivation, the guard (each pattern, deny and allow
lists, forbidden field names), the refusal to write, and a publish round trip to a
local bare repository that checks idempotence and that the token never lands in
the git config.
