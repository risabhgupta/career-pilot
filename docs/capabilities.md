# Capabilities

What Career Pilot can do today, and which file defines each behaviour.

## Discovery

- **Email sweep** (job alerts, recruiter mail, ATS acknowledgements, rejections,
  assessments, interview invites). Query patterns: `bots/career-pilot/knowledge/source_registry.md`.
- **LinkedIn logged-out guest search** (`scripts/discovery/linkedin_guest_search.py`): at
  least 3 s between calls, stops on HTTP 429, resumes later. Read-only.
- **Public ATS APIs** (`scripts/discovery/ats_sweep.py`): Greenhouse, Lever (global and EU),
  Ashby, SmartRecruiters, Workable, Recruitee, Personio. **Workday CXS**
  (`workday_cxs.py`) and **Arbeitnow** (`arbeitnow_feed.py`) have their own scripts.
- **Rotating source sets** by `round mod 4` so consecutive rounds do not look at the same
  places only, plus **new-board discovery** (25+ new boards per discovery round).
- **Dedupe** (`dedupe.py`) by job id, URL and normalised (company, title, city) against
  `seen.jsonl` and the tracker. First-seen date is kept for freshness checks.

## Decide

- **Score** (`score.py`): skills 40, seniority 20, domain 15, location 10, freshness 10,
  sponsorship stated 5. 70+ applies, 55-69 goes to the backlog, below 55 is dropped.
- **Pre-flight (skill step 6a):** sponsorship refusals, years of experience computed from
  CV dates, seniority band, hard requirements, a truthful-fill check of every required
  field, approved values only for pay, notice and start date.
- **Per-company limits** (`company_check.py`): cap, excluded companies, recent rejections.
- **Minimum-per-round guarantee** through widening rings (backlog, 72 h, 7 d, 14 d with
  tier-2 companies, new-board discovery). The score bar is never lowered.

## Apply

- Employer site first; LinkedIn Easy Apply only as an owner-enabled fallback for roles with
  no employer posting; never two channels for one role.
- Answers come from the answer bank, earlier approved answers, then plain CV facts.
  `unknown_question_policy` decides what happens next (`hold` or `infer_and_report`).
- "How did you hear about us?" is answered from the real source (for example "Careers site").
- Logins via vault secure fill only. Captcha: one attempt, then the owner's list.
- Known environment limits (upload widgets, captcha flows, rate limits) are listed for the
  owner with links instead of retried blindly.

## Track and report

- **Tracker rows** with source, ATS, score, pre-flight result, CV file and evidence.
- **Digest** (`job-digest`): action items first, counts, changes, pipeline, referral block.
- **Analytics** (`analytics-optimizer`): response and funnel metrics with sample-size gates;
  recommendations need 20+ mature applications and the owner's yes.
- **Round report:** action items, submitted and running total, grouped questions and
  inferred answers, roles for the owner to do by hand, sources and backlog, one analytics line.

## Prepare

- **Interview prep** for screens, interviews and online assessments, from real facts only.
- **ATS CV builder** with per-JD keyword gap questions; **profile presence** text for
  LinkedIn, GitHub and articles.

## After you apply (v0.5.0)

- **Hiring inbox** (`skills/hiring-inbox`, `scripts/pipeline/inbox.py`,
  `status.py`): labels acknowledgement, rejection, online assessment, interview,
  recruiter reach-out, offer, action needed and phishing review. Drafts only.
  Tracker updates are proposals. Calendar items are not created. Assessments
  are not opened.
- **Comp policy and offers** (`comp-offers`, `comp.py`, `offers.py`): public
  research is a citation until the owner sets `approved: true`. Missing bonus
  or equity is not treated as zero. Currencies are not mixed.
- **Owner handoff** (`owner-handoff`, `handoff.py`): Ashby or Workable upload
  failures, new Workday accounts, captcha, missing vault logins and unapproved
  questions, each with a URL and a why. No passwords stored.
- **Interview brief** (`interview-brief`, `brief.py`): posting excerpt, skill
  overlap, do-not-claim gaps, copied stories and quoted notes. Headcount,
  funding and news stay empty unless a note you passed in says them.
- **Answer bank** (`answer-bank`, `answers.py`): question types. Conflict,
  outside-business, relatives and criminal-record questions are held rather
  than answered No, unless the row is `owner_approved`.
- **Follow-up cadence** (`application-followup`, `followups.py`): no draft
  before `min_followup_days` (default 7) and none after `max_followups`
  (default 2). Live interviews and assessments are not nudged.

## Referrals (draft-only)

- Sources: LinkedIn data export provided by the owner, two-way email correspondents found
  with read-only search, people the owner names, public pages. No logged-in LinkedIn crawling.
- Output: up to 3 short personal drafts per review, a tracker of asks with +4 / +7 day
  follow-up reminders. The owner sends every message.
