---
name: answer-bank
description: >-
  Look up an application question in the answer bank by type, and hold
  conflict, outside-business, relatives and criminal-record questions instead
  of answering No. Use when a form asks something, when onboarding writes the
  bank, or when the owner approves a new answer. Compensation still goes
  through the comp-offers approval gate.
license: MIT
metadata:
  version: "1.0"
  bot: career-pilot
---

# Answer bank

The bank is `local/answer_bank.md`, copied from
`bots/career-pilot/templates/answer_bank.example.md`.
Columns: question pattern, type, answer, scope, approved date, policy.

Types: `work_authorization`, `sponsorship`, `compensation`, `notice`,
`start_date`, `relocation`, `demographic`, `consent`, `legal`, `source`,
`essay`, `other`.

```bash
python scripts/pipeline/answers.py local/answer_bank.md \
  --question "Do you have a conflict of interest?"
```

`action=use` means the answer may be typed. `action=hold` means the
application stays unsubmitted and the question goes to the owner (or the
`unknown_question_policy` path in `auto-apply-job-cycle`, which still cannot
infer these).

Holds:

- Conflict of interest, outside business activity, relatives, criminal record,
  termination, lawsuits and "worked at this company before" stay on hold
  even if the cell says No, unless policy is `owner_approved` and the answer
  is non-empty. A blanket No is not assumed.
- Compensation always holds here. The figure comes from an approved comp
  policy (`comp-offers`).
- Consent holds unless policy is `owner_approved`. Optional marketing stays unticked.
- An empty answer, `hold`, or no matching row is a hold.

When the owner answers, add a row with the approval date, the scope
(one employer or all) and `owner_approved`. Do not widen the scope.

An older four-column bank still parses. Sensitive rows in that shape are
holds until the policy column says `owner_approved`.
