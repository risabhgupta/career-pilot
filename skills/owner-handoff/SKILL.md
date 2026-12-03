---
name: owner-handoff
description: >-
  Queue applications the assistant cannot finish, with the exact URL and the
  reason: Ashby or Workable upload failure, a new Workday account, captcha,
  a missing vault login, an unapproved question, or a phishing review. Use
  when an apply round blocks or the owner asks what is waiting on them.
  Never stores a password and never retries a captcha.
license: MIT
metadata:
  version: "1.0"
  bot: career-pilot
---

# Owner handoff

Blocked applications go to `local/handoff.yaml`. Copy the shape from
`bots/career-pilot/config_examples/handoff.example.yaml`.

```bash
python scripts/pipeline/handoff.py enqueue local/handoff.yaml \
  --kind captcha --url https://jobs.example.com/apply/1 \
  --company "Example Corp" --role "Senior Backend Engineer" \
  --why "Captcha was not solved on the only attempt." \
  --out local/handoff.yaml
```

Kinds: `ashby_upload`, `workable_upload`, `workday_account`, `captcha`,
`portal_password`, `unknown_question`, `phishing_review`.

Rules:

- Every open item has an `https` URL and a why. The digest lists both.
- One captcha attempt, then this queue. Do not try again in the same round.
- Workday accounts are created by the owner with the vault saving the login
  on the sign-up page. Do not invent a password or put one in the queue.
- Ashby and Workable upload failures are listed, not retried blindly.
- An unknown required question uses kind `unknown_question` and stays unsubmitted.
- The script refuses items that contain a password, token, code or cookie field.
- Duplicates (same kind and URL, still open) are not added twice.
- Close an item only after the owner says it is done. Set `status: done`.

Show the queue with `python scripts/pipeline/handoff.py list local/handoff.yaml`.
Lead the round report with open items.
