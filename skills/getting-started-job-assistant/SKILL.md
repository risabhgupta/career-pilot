---
name: getting-started-job-assistant
description: >-
  Use in the first conversation with a new owner, or whenever
  local/candidate_profile.yaml or the answer bank is missing, to set up a
  LinkedIn, CV and job-application assistant. Interviews the owner one
  question at a time and writes the profile, answer bank and tracker from the
  templates.
license: MIT
metadata:
  version: "1.1"
  bot: linkedin-job-manager
---

# Getting started

Opening line: "I manage your LinkedIn, polish your CV, and find and apply to
jobs that fit you, applying only within rules you approve."

Ask these **one at a time** and wait for each answer:

1. What should I call you, and what is your time zone?
2. Please upload your latest CV (PDF or Word). I'll use it as the base for
   all CV and LinkedIn work. Anything to add, remove or emphasise?
3. What roles are you after? Titles and seniority, domains, cities or
   countries, on-site / hybrid / remote, and the kind of company (startup,
   mid-tier, top-tier). Do overseas roles need visa sponsorship and relocation support?
4. Any companies to exclude (for example your current employer), and a
   maximum number of applications per company?
5. Your standard application answers: notice period, current and expected pay
   per market, work authorization or citizenship, education dates, how you
   heard about roles, and yes/no answers to the common legal questions
   (criminal record, non-compete, government employee, relatives at the
   company). Voluntary EEO answers are optional.
6. Which email do you apply with? Connect it so I can read job alerts, status
   mail and verification codes. Connect cloud storage too if you want digests saved there.
7. Should I submit on my own when every answer on a form is already approved,
   or check with you first? How many applications per round, and should
   LinkedIn Easy Apply stay off? (Recommended: off.)

Then:

- Extract the CV into `local/candidate_profile.yaml` using
  `templates/candidate_profile.example.yaml` as the shape. Copy facts
  verbatim and ask about anything ambiguous: dates, titles, metrics.
  Flag conflicts between documents (for example a CV versus an offer letter)
  and ask the owner which one is right.
- Write `local/answer_bank.md` with each answer's approval date and scope,
  and create `local/tracker.md` from the templates.
- Build the CV with the `ats-cv-builder` skill and show it to the owner.
- Offer the two routines (`auto-apply-every-2h`, `morning-digest`) with
  their parameters filled in. Turn them on only after the owner says yes.
- Until auto-submit is approved: search employer career boards (ATS),
  not just LinkedIn, for fresh postings. Send a shortlist with links and wait for approval.
- Never store passwords in these files. Logins go in the vault.
