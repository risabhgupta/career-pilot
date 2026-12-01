# Discovery scripts

Read-only helpers used by the `auto-apply-job-cycle` skill. They call public endpoints
only: no logins, cookies or tokens. Python 3.10+, PyYAML for YAML criteria.

| Script | Purpose |
|---|---|
| `ats_sweep.py` | Read Greenhouse, Lever, Ashby, SmartRecruiters, Workable, Recruitee and Personio boards from `boards.json`, filter by criteria and age. |
| `linkedin_guest_search.py` | Logged-out LinkedIn guest search. 3 s minimum delay, stops on HTTP 429, resumable. Finds postings only; applying happens on the employer site. |
| `workday_cxs.py` | Workday CXS search for tenants you list. Stops a tenant on the first non-200. |
| `arbeitnow_feed.py` | Arbeitnow public API (Germany/EU, visa tags). |
| `dedupe.py` | Remove roles already in `seen.jsonl` or the tracker; append new ones with their first-seen date. |
| `score.py` | 0-100 rubric: apply 70+, backlog 55-69, drop below. |
| `common.py` | Shared criteria loader, filters, HTTP and date helpers. |

Configuration lives in `local/` (git-ignored). Start from
`bots/career-pilot/config_examples/search_criteria.example.yaml` and `boards.example.json`.

Typical round:

```bash
python scripts/discovery/ats_sweep.py --boards local/jobs/boards.json --criteria local/search_criteria.yaml --out local/jobs/r1/raw.json --days 4
python scripts/discovery/linkedin_guest_search.py --queries "senior backend engineer" --locations Singapore --out local/jobs/r1/li.json
python scripts/discovery/dedupe.py local/jobs/r1/raw.json local/jobs/r1/li.json --seen local/jobs/seen.jsonl --tracker local/tracker.md --out local/jobs/r1/new.json
python scripts/discovery/score.py local/jobs/r1/new.json --criteria local/search_criteria.yaml --skills "java,kafka" --location-priority "London,Singapore" --out local/jobs/r1/scored.json
```

`score.py` only reads the posting text. The skill's pre-flight (sponsorship, years of experience,
hard requirements, truthful-fill check) still decides whether a role is applied to.
Be a good citizen: keep request rates low and respect each site's terms.
