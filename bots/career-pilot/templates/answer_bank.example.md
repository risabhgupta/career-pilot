# Answer bank (EXAMPLE)

Copy to `local/answer_bank.md` (git-ignored). Each answer records **when**
the owner approved it, its **scope**, and a **policy**. The bot uses an
answer only when `scripts/pipeline/answers.py` returns `action=use`.

Policy `owner_approved` is an explicit yes to that cell. Policy `hold` (or a
blank policy on a sensitive question) is not an answer. Conflict of interest,
outside business activity, relatives, and criminal-record questions are not
defaulted to No.

Policy `owner_default` is the owner's standing answer. It is honoured for
conflict-style questions and ordinary rows. It never unlocks legal disclosures
(criminal, credit, regulatory) or ID numbers; those need an `owner_approved` row
(legal) or the owner's input per application (ID numbers, never stored here).
To set a standing answer for conflict-style questions, the owner changes the
"Outside business activity" row to answer `No`, scope `all`, policy `owner_default`.

Compensation rows are notes. The figure typed on a form comes from an
approved `local/comp_policy.yaml`, not from this table.

If the answer depends on the country, name that country in the question
pattern (`in Germany`, `in the United States`). That row then matches only a
question that names the same country. A scope such as `per country` does not
do this on its own.

| Question pattern | Type | Answer | Scope | Approved | Policy |
|---|---|---|---|---|---|
| Notice period | notice | 1 month | all | YYYY-MM-DD | owner_approved |
| How did you hear about us | source | Careers site | per source | YYYY-MM-DD | owner_approved |
| Authorised to work in the country without sponsorship | work_authorization | No | Country B | YYYY-MM-DD | owner_approved |
| Will you require visa sponsorship | sponsorship | Yes (Country B), No (Country A) | per country | YYYY-MM-DD | owner_approved |
| Willing to relocate | relocation | Yes | all | YYYY-MM-DD | owner_approved |
| Earliest start date | start_date | 1 month after offer, subject to visa processing | overseas | YYYY-MM-DD | owner_approved |
| Expected compensation | compensation | | per market | | hold |
| Criminal record or regulatory discipline | legal | | all | | hold |
| Credit event: CCJ, IVA, bankruptcy or debt management plan | legal | | all | | hold |
| Government ID number (tax id, national id, passport number) | id_number | | per application | | hold |
| Non-compete or restrictive covenant | legal | No | all | YYYY-MM-DD | owner_approved |
| Government or public-sector employee | legal | | all | | hold |
| Relatives or close relationships at the company | legal | | per employer | | hold |
| Outside business activity or conflict of interest | legal | | per employer | | hold |
| Worked at this company before | legal | | per employer | | hold |
| Gender (voluntary) | demographic | Decline to self-identify | all | YYYY-MM-DD | owner_approved |
| Race, ethnicity, veteran or disability (voluntary) | demographic | Decline to self-identify | all | YYYY-MM-DD | owner_approved |
| AI-assisted screening consent | consent | | per company | | hold |
| Interview recording or transcription consent | consent | | per company | | hold |
| Optional marketing or talent-community consent | consent | leave unticked | all | YYYY-MM-DD | owner_approved |

## Essays and free text (approved drafts)

- **Why this company:** `<approved text, company-scoped>`
- **A system you are proud of:** `<approved text>`

## Pending questions for the owner

- `<exact question wording>`: `<company / role / URL>` (asked YYYY-MM-DD)
