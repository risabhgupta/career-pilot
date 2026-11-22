# Contributing

## Ground rules

1. **No personal data, no secrets.** Use placeholders (`{{candidate_name}}`)
   and `example.com` addresses. Real data goes in `local/` (git-ignored).
2. Keep everything agent-agnostic. Describe capabilities ("email connector",
   "browser") rather than one vendor's tool names, unless you add a mapping in
   `docs/importing.md`.
3. Run `python scripts/validate.py` before opening a PR.

## Add a bot

1. `cp -r bots/linkedin-job-manager bots/<slug>` (slug: lowercase, hyphens).
2. Edit `bot.yaml` (`schemas/bot.schema.json`), `routines/`, `knowledge/`,
   `templates/`.
3. Add or reuse skills in `skills/`.
4. Add the bot to `llms.txt` and `CHANGELOG.md`.

## Add a skill

- Folder `skills/<name>/` with `SKILL.md`. The frontmatter needs `name` (which
  matches the folder) and `description` (what it does + when to use it).
  Optional parts: `scripts/`, `references/`, `assets/`.
- Keep `SKILL.md` short. Move long reference material to `references/`.

## Commits and PRs

- [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:` …).
- CI must be green: validation, markdownlint, gitleaks.
