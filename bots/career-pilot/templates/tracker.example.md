# Application tracker (EXAMPLE)

Copy to `local/tracker.md` (git-ignored). One row per attempt. Change
`Status` only from evidence (a confirmation page or an email).

Statuses: `Submitted`, `Acknowledged`, `Assessment due <date>`, `Interview invite`,
`Offer`, `Rejected`, `Action needed`, `Needs owner`, `Backlog`, `Withdrawn`.

Write a pipe inside a cell as `\|` (a title such as `Engineer \| Platform`).
An unescaped pipe in the role is kept in that column so Status does not shift.

<!-- AUTO-APPLY LOCK lines are written and removed here by the auto-apply skill. -->

| Date | Company | Role | Location | Source | URL / Job ID | Posted | Score | Status | Evidence |
|---|---|---|---|---|---|---|---|---|---|
| 2026-01-15 | Example Corp | Senior Backend Engineer | City A | LinkedIn → Greenhouse | https://boards.greenhouse.io/example/jobs/123 | 2026-01-14 | 84 (Java, Kafka, payments) | Acknowledged | ack email 2026-01-15 |
| 2026-01-15 | Sample Labs | Staff Engineer, Platform | City B | ATS API (Lever) | https://jobs.lever.co/sample/abc | 2026-01-13 | 77 | Needs owner | new question: AI screening consent |
| 2026-02-01 | Northwind Trading | Backend Engineer | City A | Greenhouse | https://boards.greenhouse.io/northwind/jobs/456 | 2026-01-20 | 81 | Offer | offer mail 2026-02-01 |

## Running totals

- Submitted: 0
- Interviews: 0
- Assessments pending: 0
