---
name: application-followup
description: >-
  Draft a follow-up for a submitted application only after the minimum quiet
  days, and stop after a small number of drafts. Use on the follow-up cadence
  routine or when the owner asks who to nudge. Skips rejections, live
  interviews and assessments. Never sends the draft.
license: MIT
metadata:
  version: "1.0"
  bot: career-pilot
---

# Application follow-up

This is for silence after a submission. Referral asks keep their own +4 / +7
day reminders in `referral-finder`. Do not mix the two.

Default: do not draft a nudge before 7 days after the last touch
(`min_followup_days`), and stop after 2 drafts (`max_followups`).

```bash
python scripts/pipeline/followups.py local/followups/rows.json \
  --today YYYY-MM-DD --min-days 7 --max-touches 2 \
  --out local/followups/plan.json
```

Each row needs `company`, `role`, `status`, `submitted`, optional
`last_touch` and `touches`. See
`bots/career-pilot/config_examples/followup_rows.example.json`.

Actions:

- `wait` / `under_min_days`: say nothing to the employer. Do not draft.
- `draft` / `due`: show the owner the text. `send` is false.
- `stop` / `max_touches`: no further draft.
- `skip`: rejections, withdrawals, offers, interviews, assessments,
  needs-owner rows, and anything not yet submitted. Live loops are already
  on the digest. Do not nag them.
- `no_date`: ask the owner. Do not invent the applied date.

The draft only says the role, the company and the applied date, and that the
owner is still interested. It does not add a new achievement. The owner sends
it, if anyone does.
