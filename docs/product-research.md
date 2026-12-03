# Product research for 0.5.0

Notes from a pass over public product pages and open-source agents in
December 2026, what this release implemented, and what it left out.
Figures below are attributed to the page that printed them. This file does
not add a market-size or outcome statistic of its own.

## What I looked at

**Trackers.** A Simplify comparison dated 12 November 2026, written from each
vendor's own pages, is the clearest public feature matrix I found:
[Simplify, Teal, Huntr, Notion, spreadsheet](https://simplify.jobs/blog/best-job-application-trackers-2026).
On that page, Simplify's tracker is filled when its Copilot extension sees a
submission, and a connected Gmail account suggests status changes the person
accepts or dismisses. Teal is described as a CRM: statuses from bookmarked
through accepted, contacts, notes, checklists and email templates
([Teal's CRM page](https://www.tealhq.com/tool/job-search-crm)). Huntr is
described as a kanban board with contacts, interview dates and autofill.
Teal also sells recorded interview practice as a separate tool
([AI Interview Practice](https://www.tealhq.com/tools/ai-interview-practice)).

**ATS match and apply.** [Jobscan Autopilot](https://www.jobscan.co/autopilot)
describes a resume-to-job match, keyword gaps, resume edits the user approves,
applying on the company site, tracking, and a nudge to follow up.
[Jobscan's own tutorial](https://www.jobscan.co/jobscan-tutorial) separates a
match rate against one posting from a general resume grade, and lists hard
skills ahead of softer keywords. Career Pilot already has an ATS checker and
keyword-gap report, so 0.5.0 does not rebuild that.

**Pay.** [Levels.fyi's 2026 comparison of salary sites](https://www.levels.fyi/compare/best-salary-websites/)
tells the reader to cross-check a company's level (base, stock, bonus), the
range on the posting, and public H-1B filings, and not to treat one site as
the whole package. A [F1Jobs note on prevailing wage and LCA data](https://www.f1jobs.io/resources/blog/salary-research-benchmarks-international-candidates)
names four public US sources (DOL LCA disclosures, Levels.fyi, BLS wage
statistics, the USCIS H-1B employer hub) and points out that an LCA wage is
base, not equity. 0.5.0 stores those citations. It does not call the sites.

**Recruiter mail and nudges.** [Glassdoor's recruiter guide](https://www.glassdoor.com/blog/guide/how-to-talk-to-a-recruiter/)
says to send a short follow-up within a day after a conversation you already
had, naming the role, and to write down what was discussed. That is different
from nudging an application that has gone quiet. 0.5.0 keeps the quiet-period
rule as a product default (7 days, two drafts), not as a claim that 7 is an
optimal measured interval.

**Open-source agents.** [career-ops](https://github.com/career-ops-hq/career-ops)
is a local MIT-licensed agent: score a job, draft a CV and answers, and leave
submit to the person. Its `prepare-application.mjs` path is documented as
never POSTing ([pull request 1248](https://github.com/career-ops-hq/career-ops/pull/1248)).
The project's agent instructions treat postings and email as untrusted data
and require generated claims to trace to the user's own files.
[ai-job-search-agent](https://github.com/HimadriTrying/ai-job-search-agent)
is a smaller local agent with the same two hard rules (an honesty check
against a facts file, and no autonomous submit) plus offer-negotiation
scripts. I am not describing either project as popular; the search showed
career-ops actively documented, and the other as a small public example of
the same rules.

Career Pilot already submits on an employer site when every answer is
approved. 0.5.0 does not widen that. It tightens everything after the
application, where a wrong send or a made-up number does the damage.

## What shipped

| Gap | Where it lives |
|---|---|
| Classify hiring mail and draft a reply | `skills/hiring-inbox`, `scripts/pipeline/inbox.py` |
| Propose a tracker status and a calendar item | `scripts/pipeline/status.py` |
| Pay and work model only after owner approval | `skills/comp-offers`, `scripts/pipeline/comp.py` |
| Compare offers without filling missing pay with zero | `scripts/pipeline/offers.py` |
| Blocked applications with URL and reason | `skills/owner-handoff`, `scripts/pipeline/handoff.py` |
| Interview brief that does not invent company facts | `skills/interview-brief`, `scripts/pipeline/brief.py` |
| Answer bank that will not default conflict-style questions to No | `skills/answer-bank`, `scripts/pipeline/answers.py` |
| Follow-up drafts that wait out a quiet period | `skills/application-followup`, `scripts/pipeline/followups.py` |

Routines `inbox-triage` and `follow-up-cadence` ship disabled. Research
sources and the explicit non-goals are this file.

## What I did not ship, and why

- **A live interview or online-assessment copilot.** That is a way to cheat
  a loop, and the existing rule is that the owner starts a test.
- **Logged-in LinkedIn crawling, connection requests, or auto-send.** The
  0.4.0 defaults stay: drafts only, the owner sends, LinkedIn guest search
  is read-only.
- **A hosted Gmail integration or a browser autofill extension.** Simplify,
  Teal and Huntr are products with extensions. This repo is a template. The
  classifier runs on message text the agent's email connector already has.
- **Live calls to salary sites or government wage files.** A script that
  "looks up" a number it cannot fetch would invent one. Citations are stored
  until the owner approves an amount.
- **Kanban UI, video mock interviews, automatic calendar booking, automatic
  offer acceptance.** Not testable as plain skills, and each one takes an
  action the owner should take.
- **A change to the approved-submit path.** career-ops never submits.
  Career Pilot submits when the answer bank and the pre-flight checks pass.
  0.5.0 does not add channels or lower that bar.

## Later

- Import an owner-downloaded wage file (for example a DOL disclosure the
  owner saved) into comp-policy sources, still without setting `approved`.
- Create a calendar event only after the owner accepts a specific proposal id.
- Match status mail on a requisition id when the tracker has one and the
  subject line repeats it.
- Keep referral follow-ups on their own +4 / +7 schedule. Do not fold them
  into the application quiet period.
