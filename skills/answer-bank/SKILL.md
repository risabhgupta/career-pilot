---
name: answer-bank
description: >-
  Look up an application question in the answer bank by type, classify
  sensitive ones (ID numbers, legal and credit disclosures, conflict-style
  questions), and hold them unless the owner approved an answer or set a
  standing default for conflict-style questions. A pattern that names a country
  matches only questions that name the same country. Use when a form asks
  something, when onboarding writes the bank, or when the owner approves a new
  answer. Compensation still goes through the comp-offers approval gate.
license: MIT
metadata:
  version: "1.2"
  bot: career-pilot
---

# Answer bank

The bank is `local/answer_bank.md`, copied from
`bots/career-pilot/templates/answer_bank.example.md`.
Columns: question pattern, type, answer, scope, approved date, policy.

Types: `work_authorization`, `sponsorship`, `compensation`, `notice`,
`start_date`, `relocation`, `demographic`, `consent`, `legal`, `id_number`,
`source`, `essay`, `other`.

Policies: `owner_approved` (explicit yes to that cell and scope), `owner_default`
(the owner's standing answer; honoured for conflict-style questions and ordinary
rows, never for legal disclosures or ID numbers) and `hold`.

```bash
python scripts/pipeline/answers.py local/answer_bank.md \
  --question "Do you have a conflict of interest?"
```

`action=use` means the answer may be typed. `action=hold` means the
application stays unsubmitted and the question goes to the owner (or the
`unknown_question_policy` path in `auto-apply-job-cycle`, which still cannot
infer these).

Question classes (the result carries `class` and `handoff_kind` when it holds):

- `id_number`: PAN, Aadhaar, passport, SSN, national insurance, tax id. Never read
  from the bank, even if a row exists. The owner supplies it for one application
  and it is never stored. Queue `id_number` (`owner-handoff`).
- `legal_disclosure`: criminal record, credit events (CCJ, IVA, bankruptcy, debt
  management), regulatory discipline, dismissal, lawsuits, sanctions. Never
  guessed. The owner answers once; store it on an `owner_approved` row with its
  scope. `owner_default` does not unlock these. Queue `legal_disclosure` until then.
- `conflict`: conflict of interest, outside business activity, relatives, public
  official, competing business, directorships, "worked at this company before".
  Held unless the row is `owner_approved`, or the owner chose a standing answer
  (policy `owner_default`, mirrored in `conflict_questions` of the application
  policy). Without one, a blank cell or a default No is not an answer.

Other holds:

- Compensation always holds here. The figure comes from an approved comp
  policy (`comp-offers`).
- Consent holds unless policy is `owner_approved`. Optional marketing stays unticked.
- An empty answer, `hold`, or no matching row is a hold.

When the owner answers, add a row with the approval date, the scope
(one employer or all) and `owner_approved`. Do not widen the scope.

A row whose question pattern names a country matches only a question that
names that same country. It does not match a question about a different
country, or a question that names none. The country has to be written in the
pattern; the scope column is not a country filter. "US" and "U.S." mean the
United States, and the word "us" does not. Europe and the EU are one region,
not a stand-in for Germany, France, or another member state. A pattern that
names no country can still match a question that names one.

"How did you hear about us?" is not stored per job. `heard_about()` in
`answers.py` returns the real source: `Careers site` (or the closest dropdown
option) for an employer's own board, LinkedIn only when the job was found there.

An older four-column bank still parses. Sensitive rows in that shape are
holds until the policy column says `owner_approved`.
