---
name: referral-finder
description: >-
  Use when the owner wants referrals or warm intros at target companies, asks
  who they know at a company, or a strong application has had no reply for 10+
  days. Finds possible referrers from the owner's own data (LinkedIn data
  export, past email correspondents, people they name) and public sources,
  drafts short referral requests for the owner to send, and tracks asks and
  follow-ups locally. Draft-only; never automates LinkedIn.
license: MIT
metadata:
  version: "2.0"
  bot: career-pilot
---

# Referral finder (draft-only, LinkedIn read-only)

Referrals help (Ashby Talent Trends 2025: about 40% of referred candidates reach
an interview), but every ask is a personal message from the owner. This skill
researches and drafts; the owner sends.

## Hard rules

- Never send messages, InMails, emails or connection requests. Never like,
  comment on or follow anyone, and never "warm up" contacts with engagement or
  behaviour mimicry. The owner sends every message.
- LinkedIn is read-only and never crawled with the owner's logged-in session
  (that risks the account and breaks LinkedIn's terms). Sources are:
  1. **LinkedIn data export** the owner provides (Settings > Data privacy > Get a
     copy of your data > Connections), saved as `local/private/Connections.csv`.
  2. **Inbox correspondents**: people the owner has already emailed or been emailed
     by, found with read-only email search (see "Inbox mining").
  3. People the owner names.
  4. Public, logged-out sources: engineering blogs, conference talks, public GitHub
     orgs, public alumni pages.
- Former-employer colleagues are the warmest source. Never contact current-employer
  colleagues about leaving.
- Store only: name, current company, role, how the owner knows them, a public profile
  URL, and the date and subject of the last real exchange. No personal emails or phones
  unless the owner gives them for a specific ask.
- Everything stays under `local/` (git-ignored). Nothing in this skill's output is
  committed or shared beyond the owner.

## Steps

1. **Targets.** Take high-score roles from the tracker or `local/jobs/backlog.md`, and
   applications with no reply after 10+ days. At most 1 ask per company per role;
   respect the per-company cap.
2. **Match** (read-only), in this order:
   - `Connections.csv` joined to the target company by name and aliases (Company
     column, normalised: lowercase, strip "Inc", "Ltd", "GmbH", punctuation).
   - Inbox mining (below) for the same company.
   - Rank: ex-teammates, then same school or program, then other 1st-degree.
     2nd-degree or alumni appear only as "intro via <mutual>", used only if the owner says so.
3. **Draft.** One short personal draft per person in
   `local/jobs/referrals/drafts_<company>.md`: how you know each other, the exact role
   and link, 2 true matching points from the CV, an easy out ("no worries if not a fit"),
   and an offer to send the CV. One role per ask. Only true facts. No bulk templates.
   Match the channel and tone of the last real exchange (email thread vs. LinkedIn message).
4. **Hand off.** Give the owner one list: person, company, why them, last contact,
   draft. The owner sends it. If they want it sent from their mailbox, put it on an
   email draft or approval card for them; never auto-send.
5. **Track** in `local/jobs/referrals/referrals.md`: company, role, person, date the
   owner says they sent it, status (drafted / asked / agreed / submitted / no reply /
   declined), next follow-up (+4 days, then +7, then stop). Remind the owner in the
   digest; never follow up yourself. Mark referred applications `source: referral`
   in the tracker so analytics can compare them with cold applications.

## Inbox mining (read-only email search)

Goal: find real people at the target company the owner has already talked to.

- Search by the company's email domain (`from:@company.com OR to:@company.com`) and by
  company name in signatures. Use the domain from the careers page, not guesses.
- Keep a person only if there is a two-way exchange (they wrote and the owner replied,
  or the reverse). Drop newsletters, no-reply senders, ATS and recruiting-platform
  mail, and one-way cold outreach.
- Record name, role (from the signature), last exchange date and subject, and a one-line
  summary of the relationship. Do not copy email bodies into the referral files.
- Recruiters who have already contacted the owner about this company are a separate
  list ("recruiter contact"), not referrers; the owner decides whether to reply.

## Efficient follow-up

- Batch: at most 3 drafts per owner review, ordered by role score and warmth.
- Reuse the owner's approved wording for the role pitch; personalise only the first
  two lines.
- Reminders come from the tracker (+4 / +7 days). Silence after the second follow-up
  closes the ask.
- Weekly: a 3-line referral block in the digest (asks open, replies, referred
  applications in process).

## Never

- Never automate LinkedIn actions or message anyone.
- Never mass-ask several people at one company.
- Never claim a closer relationship than the owner confirms.
- Never invent a shared history, employer, school or project.
