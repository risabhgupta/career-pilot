# Privacy

This repository is designed to be **shareable**. It contains definitions
only: no personal data, no credentials.

## Where personal data goes

| Data | Location | Committed? |
|---|---|---|
| CV facts, contact details, links | `local/candidate_profile.yaml` | No (git-ignored) |
| Salary, legal answers, consents | `local/answer_bank.md` | No |
| Applications and statuses | `local/tracker.md`, `local/jobs/` | No |
| Generated CVs | `local/cv/` | No |
| Logins, tokens, codes | your agent's vault / secrets manager | Never in files |

`.gitignore` excludes `local/`, `private/`, env files, token files, keys,
cookies and generated `.docx`/`.pdf` files.

## Checks

- `python scripts/pii_scan.py .` looks for phone numbers, consumer email
  addresses, salary figures, ID and card-number shapes, private keys and
  token formats.
- For owner-specific terms (your name, employers, street), add them one per
  line to `local/pii_denylist.txt` (git-ignored). The scan then fails if any of
  them appears in tracked files.
- CI runs gitleaks on the full git history.

## If something leaks

Rotate the credential first. Then remove the data from history with
`git filter-repo` and force-push after review. See `SECURITY.md`.
