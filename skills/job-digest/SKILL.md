---
name: job-digest
description: >-
  Use for the daily or on-demand job-search status digest: when a morning
  digest routine runs, or the owner asks "where do my applications stand",
  "any interviews or assessments", or "job search summary". Reconciles the
  tracker with application emails and writes a dated digest document.
license: MIT
metadata:
  version: "1.0"
  bot: linkedin-job-manager
---

# Job-search digest

1. Read the tracker (`local/tracker.md`).
2. Search email for the last 24 h (72 h on Mondays, or since the last digest)
   using the status queries in `bots/linkedin-job-manager/knowledge/source_registry.md`:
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
5. Do not reply to emails, accept invites, open assessment links or apply.
6. Send the owner the document link and a 2-3 line summary. If nothing changed, say so in one line.
