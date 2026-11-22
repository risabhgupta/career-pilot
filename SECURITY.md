# Security policy

- This repository must never contain credentials or personal data. CI runs
  gitleaks and a personal-data scan on every push and pull request.
- If a secret is committed, **rotate it first**, then purge it from history
  (`git filter-repo`) and force-push after review.
- Report issues privately to the repository owner rather than opening a
  public issue.
