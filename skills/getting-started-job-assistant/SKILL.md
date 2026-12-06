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
  version: "1.4"
  bot: career-pilot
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
5. Your standard application answers: notice period, work authorization,
   education dates, and how you heard about roles. Expected pay is stored per
   market in `local/comp_policy.yaml` and is not typed on a form until you set
   `approved: true` for that market. Conflict of interest, outside business,
   relatives, criminal record and "have you worked here before" are recorded
   as hold. A blanket No is not assumed. Say so explicitly, per employer, if
   you want one of those answered. Voluntary EEO answers are optional.
6. Which email do you apply with? Connect it so I can read job alerts, status
   mail and verification codes. Connect cloud storage too if you want digests saved there.
7. When a form asks something not in your answer bank, should I **hold** the
   application and ask you (default, safest), or **fill the most confident truthful
   answer, submit, and report what I inferred** so you can correct it later
   (`unknown_question_policy`)? Either way I never invent facts, never tick optional
   consents, and ask first about legal, immigration, salary and consent questions.
   For "How did you hear about us?" I answer from the real source: "Careers site"
   for jobs found on an employer's own board, LinkedIn only when found there.
8. Should I submit on my own when every answer on a form is already approved,
   or check with you first? How many applications per round, and should
   LinkedIn Easy Apply stay off? (Recommended: off; it is used only as a fallback
   when a role has no employer posting, if you turn it on.)
9. Do you want referral help? If yes, export your LinkedIn connections
   (Settings > Data privacy > Get a copy of your data > Connections) to
   `local/private/Connections.csv`; I will only draft messages for you to send.

Then:

- Extract the CV into `local/candidate_profile.yaml` using
  `templates/candidate_profile.example.yaml` as the shape. Copy facts
  verbatim and ask about anything ambiguous: dates, titles, metrics.
  Flag conflicts between documents (for example a CV versus an offer letter)
  and ask the owner which one is right.
- Write `local/answer_bank.md` from the template, including the type and
  policy columns, and create `local/tracker.md`. Copy
  `config_examples/comp_policy.example.yaml` to `local/comp_policy.yaml`
  and leave `approved` false until the owner sets a number.
- Copy `config_examples/application_policy.example.yaml` to
  `local/application_policy.yaml` and fill it from the answers above: the
  new-question policy, the per-company cap and excluded companies, notice period,
  and the "How did you hear about us?" default. Leave `legal_disclosures`,
  `id_numbers` and `consents` as shipped: criminal, credit and regulatory
  questions are asked once and stored, ID numbers are asked per application and
  never stored, binding authorisations (arbitration, NDA, background check) need
  a per-employer yes. Set `conflict_questions.policy: owner_default` and a
  `default_answer` only if the owner says so in those words.
- Offer the dashboard (`dashboard-publisher`): a static page of applications,
  upcoming interviews and action items. Copy `config_examples/dashboard.example.yaml`
  to `local/dashboard.yaml`. For hosting, ask which GitHub Pages repository to use
  and for a token limited to that repository, kept in an environment variable.
- Build the CV with the `ats-cv-builder` skill and show it to the owner.
- Offer the routines (`auto-apply-every-2h`, `morning-digest`, `inbox-triage`,
  `follow-up-cadence`, `referral-scan`) with their parameters filled in,
  including `min_followup_days` (default 7). Turn them on only after the owner says yes.
- Until auto-submit is approved: search employer career boards (ATS),
  not just LinkedIn, for fresh postings. Send a shortlist with links and wait for approval.
- Never store passwords in these files. Logins go in the vault.
