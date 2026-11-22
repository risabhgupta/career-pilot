# Source registry for the auto-apply job cycle

Where fresh roles appear, how to query them, and which emails carry alerts
and status. Read this every round. Last checked 2026-11-23; "live-tested"
means it returned data that day.

Placeholders: `{{kw}}` a title keyword, `{{loc}}` a location string, `{{iso_timestamp}}` an ISO-8601 timestamp.

## 1. Email queries (Gmail syntax; add `newer_than:3d`)

Adapt the senders to the platforms the owner actually uses. Senders that
appear in the owner's own inbox should be added to `local/`, not here.

### Job alerts and recommendations

- LinkedIn alerts: `from:(jobalerts-noreply@linkedin.com OR jobs-noreply@linkedin.com OR jobs-listings@linkedin.com)`
- Naukri (India): `from:(naukrialerts@naukri.com OR info@naukri.com)`
- Hirist (India): `from:(info@hirist.tech OR info@hirist.com)`
- Cutshort (India): `from:cutshort.io`
- foundit / Monster: `from:(monsterindia.com OR foundit.in)`. Skip "beware of fraudsters" and verify mails.
- Glassdoor / Indeed / Instahyre / Wellfound: `from:(glassdoor.com OR indeed.com OR instahyre.com OR wellfound.com OR angel.co)`
- Japan: `from:bizreach.co.jp`
- Employer talent-community alerts: `subject:("jobs that match" OR "new jobs at" OR "matching jobs" OR "job alert" OR "is hiring" OR "early applicant")`
- Recruiters (people): `newer_than:7d (subject:(opportunity OR role OR position OR opening OR hiring) OR "your profile") -from:(linkedin.com naukri.com hirist.tech cutshort.io monsterindia.com glassdoor.com indeed.com) -category:promotions`

### Application status

- Typical ATS senders: `greenhouse-mail.io` (eu./us.), `myworkday.com` (per-employer subdomain), `hire.lever.co`, `ashbyhq.com`, `ats.rippling.com`, `smartrecruiters.com`, `talent.icims.com` (`+autoreply`), `workablemail.com`, `successfactors`, `taleo.net`, and employer `do_not_reply@` / `noreply@` addresses.
- Acknowledged: `subject:("application received" OR "thank you for applying" OR "thanks for applying" OR "thank you for your application" OR "application submitted")`
- Rejected: `("unfortunately" OR "not to move forward" OR "other candidates" OR "not be progressing" OR "position has been filled" OR "decided to pursue")`
- Assessment: `(codesignal OR hackerrank OR codility OR karat OR hirevue OR "online assessment" OR "coding challenge" OR "take-home")`
- Interview / next step: `(interview OR "next steps" OR "schedule a call" OR calendly OR "availability" OR "phone screen") -from:(linkedin.com naukri.com)`
- Account / one-time code / verify: `subject:(verify OR verification OR "confirm your email" OR "activate your account" OR "one-time")`
- Status update: `subject:("status update" OR "application update" OR "your application")`

## 2. LinkedIn guest search (discovery only, live-tested)

`https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords={{kw}}&location={{loc}}&f_TPR=r86400&f_E=4&start=0`

- `f_TPR`: r86400 = 24 h, r259200 = 72 h, r604800 = 7 d. `f_E`: 4 = mid-senior, 5 = director. `f_JT=F` = full-time. Page with `start` += 10 (cap ~1,000 results).
- About 20-25 rapid calls trigger HTTP 429. Sleep 3-5 s between calls and stop on 429.
- Job id: `data-entity-urn="urn:li:jobPosting:<id>"`. Details: `https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/<id>`.
- Location strings look like `Bengaluru, Karnataka, India`, `Singapore`, `London, England, United Kingdom`, `Berlin, Germany`, `Tokyo, Japan`, `New York, United States`, `Remote`.
- Do **not** set `f_AL=true`, which returns Easy Apply only. Easy-Apply-only roles go to the owner list.

## 3. ATS public endpoints (no key needed)

| ATS | List endpoint | Notes |
|---|---|---|
| Greenhouse | `GET https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true` | `first_published`, `updated_at`; live-tested |
| Lever | `GET https://api.lever.co/v0/postings/{site}?mode=json` and EU `https://api.eu.lever.co/v0/postings/{site}?mode=json` | `createdAt` in ms epoch |
| Ashby | `GET https://api.ashbyhq.com/posting-api/job-board/{name}?includeCompensation=true` | `publishedAt`, pay ranges |
| SmartRecruiters | `GET https://api.smartrecruiters.com/v1/companies/{Id}/postings?limit=100&offset=0&country=in&releasedAfter={{iso_timestamp}}&q=engineer` | Id is case-sensitive; detail `/postings/{id}` |
| Workday CXS | `POST https://{tenant}.wdN.myworkdayjobs.com/wday/cxs/{tenant}/{site}/jobs` body `{"appliedFacets":{},"limit":20,"offset":0,"searchText":"senior software engineer"}` | limit ≤ 20; `postedOn` is text only; country facet ids come from the first response; 2,000 cap |
| Workable | `GET https://apply.workable.com/api/v1/widget/accounts/{sub}?details=true` | |
| Recruitee | `GET https://{co}.recruitee.com/api/offers` | |
| Personio | `GET https://{co}.jobs.personio.de/xml?language=en` (some on `.com`) | XML |
| Teamtailor | `GET https://{co}.teamtailor.com/jobs.rss?per_page=200` | RSS |

## 4. Aggregators and regional boards (extend for your markets)

- Google Jobs coverage via web search: `site:job-boards.greenhouse.io OR site:boards.greenhouse.io "{{loc}}" "Senior" backend`. Repeat for `site:jobs.lever.co`, `site:jobs.ashbyhq.com`, `site:myworkdayjobs.com`, `site:jobs.smartrecruiters.com` and `site:apply.workable.com`.
- India: naukri.com, instahyre.com, hirist.tech, cutshort.io, foundit.in, wellfound.com, iimjobs.com.
- Singapore: MyCareersFuture API (live-tested) `POST https://api.mycareersfuture.gov.sg/v2/search?limit=20&page=0` with body `{"search":"senior software engineer","sortBy":["new_posting_date"]}`. Detail: `GET /v2/jobs/{uuid}`. Employment Pass eligibility uses COMPASS (mom.gov.sg).
- Japan: japan-dev.com/jobs (filters "Apply from abroad" and "No Japanese required"; visa-sponsor list at japan-dev.com/companies/tags/sponsors-visas), tokyodev.com/jobs.
- Germany / EU: Arbeitnow API (live-tested) `GET https://www.arbeitnow.com/api/job-board-api` (also arbeitnow.com/visa-sponsorship-jobs), berlinstartupjobs.com, welcometothejungle.com.
- UK: GOV.UK "Register of licensed sponsors: workers" (CSV, refreshed often). Use it to check sponsorship and to discover employers (filter to "Skilled Worker").
- Thailand: th.jobsdb.com.
- US / remote: remoteok.com/api?tag=backend (live-tested), weworkremotely.com, builtin.com.
- Global: levels.fyi/jobs (browser only), hiring.cafe (browser), HN "Who is hiring" via `https://hn.algolia.com/api/v1/search_by_date?tags=story,author_whoishiring` (live-tested), workatastartup.com (login).

## 5. New-board discovery

- ATS slug datasets on GitHub: Wordhalm/ats-job-board-finder (Greenhouse/Lever/Ashby index), moonie0201/ats-directory, fyrosofttech/lastroundai-hiring-data. Filter by target cities, then confirm with the endpoint.
- For each company named in today's alerts and LinkedIn cards, fetch its careers page and grep for `greenhouse|lever|ashby|myworkdayjobs|smartrecruiters|workable|recruitee|personio|teamtailor`.
- Visa-sponsor lists: UK register, Japan Dev sponsors, Arbeitnow visa jobs.
- Recent Series B+ funding news in the target domain.

## Appendix: research sources

- Greenhouse Job Board API: docs.greenhouse.io/job-board
- Lever postings API: github.com/lever/postings-api
- Ashby: developers.ashbyhq.com/docs/public-job-posting-api
- SmartRecruiters: developers.smartrecruiters.com/reference/v1listpostings
- Workday CXS (community guides): cleanfeeds.dev/workday-jobs-api
- Recruitee: support.recruitee.com (FAQ API); Personio: github.com/personio/api-docs; Teamtailor: support.teamtailor.com; Workable: help.workable.com
- LinkedIn guest search behaviour: hyperjobs.io/ats/linkedin (429 after ~20-25 calls, 1,000 cap)
- LinkedIn automation policy: linkedin.com/help/linkedin/answer/a8068422
- Apply-early effect: resumetojobs.com/blog/greenhouse-ats-data-analysis (vendor data); Management Science field experiment on application timing (doi 10.1287/mnsc.2023.02483)
- Ghost jobs and reposts: jobspipe.dev/blog/how-to-spot-ghost-jobs
- Gmail search operators: support.google.com/mail/answer/7190
