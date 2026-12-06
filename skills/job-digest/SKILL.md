---
name: job-digest
description: >-
  Use for the daily or on-demand job-search status digest: when a morning
  digest routine runs, or the owner asks "where do my applications stand",
  "any interviews or assessments", or "job search summary". Reconciles the
  tracker with application emails and writes a dated digest document.
license: MIT
metadata:
  version: "1.3"
  bot: career-pilot
---

# Job-search digest

1. Read the tracker (`local/tracker.md`).
2. Search email for the last 24 h (72 h on Mondays, or since the last digest)
   using the status queries in `bots/career-pilot/knowledge/source_registry.md`:
   acknowledgements, rejections, assessments, interview invites, action needed.
3. Match each email to a tracker row by company and role or req id. Update the
   status **only from what the email says**. Unmatched emails go into an
   "Unmatched" list. Never guess.
4. Write a document titled `Job Search Digest YYYY-MM-DD` in the digest
   folder, containing:
   - **Action items first:** assessments and interviews with due dates in the
     owner's time zone, plus mail that needs a reply, with links.
   - Counts by status and the change since the last digest.
   - Changes today: company, role, old status → new status, evidence.
   - The full application table.
   - Never include passwords, codes, account details or salary figures.
   - Pipeline block: assessments and interviews pending with due dates; open
     referral asks and their follow-up dates (from `local/jobs/referrals/referrals.md`).
   - Weekly (Mondays): the 3-line analytics block from the `analytics-optimizer` skill.
5. Cross-check calendar events and interview emails so each upcoming screen has a
   prep doc link (see `interview-prep-assistant`). Never reply to emails, accept or
   decline invites, open assessment links or apply.
6. Updating an existing digest the same day: edit the same document, and say
   what changed since the last version rather than creating a second one.
7. Send the owner the document link and a 2-3 line summary. If nothing changed, say so in one line.
8. When messages are exported, classify them with `scripts/pipeline/inbox.py`
   and propose tracker rows with `scripts/pipeline/status.py` (`hiring-inbox`).
   Apply a status only when the evidence snippet is in the message. Do not
   create calendar events or open assessments.
9. List open items from `local/handoff.yaml` (`owner-handoff`) with the URL
   and the why, ahead of the pipeline table.
10. Mention follow-ups only when `scripts/pipeline/followups.py` says `draft`.
    Do not add a nudge for a row it marks `under_min_days`.
11. Run `python scripts/pipeline/ledger.py check local/tracker.md` and list
    unproven submissions, possible duplicates, over-cap companies and excluded
    companies under action items. A row counts as submitted only with
    `confirm:` text and a `shot:` reference in Evidence.
12. Refresh the dashboard (`dashboard-publisher`) after the document is written
    and put its link in the summary. If the privacy guard refuses, say which
    kind of data matched, not the data.
