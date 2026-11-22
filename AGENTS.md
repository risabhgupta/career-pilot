# AGENTS.md

Instructions for AI agents that clone, consume or modify this repository.
Explicit user instructions override this file. A nested `AGENTS.md` (for
example `bots/linkedin-job-manager/AGENTS.md`) wins for files under its folder.

## What this repo is

A library of portable bot definitions. It has no runtime. You, the agent,
are the runtime: read the definitions and act on them with your own tools.

## How to load a bot

1. Read `bots/<slug>/bot.yaml` (schema: `schemas/bot.schema.json`).
   - `instructions` is the bot's system prompt / persona.
   - `skills[]` are folder names under `skills/`. Load only their frontmatter
     at startup. Read the full `SKILL.md` when a task matches its `description`.
   - `connectors[]` are the capabilities the bot expects (email, calendar,
     drive, browser, vault). Map each one to your own tool. If you have no
     equivalent, say so and skip the dependent steps. Never fake one.
   - `routines[]` point to `bots/<slug>/routines/*.yaml` (schema:
     `schemas/routine.schema.json`).
2. Read every file in `bots/<slug>/knowledge/`. `guardrails.md` is binding.
3. User data comes from `local/` (git-ignored), made from `bots/<slug>/templates/`.
   If a value is missing, ask the user. Never invent it.

## Placeholders

`{{snake_case}}` tokens in routines and skills are filled from the user's
`local/candidate_profile.yaml` or from the routine's `parameters` block.
Leave a placeholder unresolved and ask the user if you have no value for it.

## Commands

- Install: `pip install -r requirements.txt`
- Validate everything: `python scripts/validate.py`
  (schemas, skill frontmatter, placeholder syntax, personal-data scan)
- Personal-data scan only: `python scripts/pii_scan.py .`
- Secret scan (if installed): `gitleaks detect --source . --no-git --redact`
- Smoke-test the CV builder:
  `python skills/ats-cv-builder/scripts/build_cv.py bots/linkedin-job-manager/templates/candidate_profile.example.yaml -o /tmp/cv.docx`

## Rules when changing this repo

- Never commit personal data: names, phone numbers, addresses, salaries,
  employer history, CVs, answer banks or trackers. They belong in `local/`.
- Never commit secrets: passwords, tokens, API keys, cookies, OTPs, vault ids.
- Skills follow the Agent Skills spec. `name` is lowercase with hyphens, at most
  64 characters, and matches its folder. `description` says what the skill
  does and when to use it, in 1024 characters or fewer.
- Keep every routine in sync with its schema. Use IANA time zones and
  5-field cron.
- Run `python scripts/validate.py` before you finish. CI runs the same check
  plus gitleaks and markdownlint.
- Add a line to `CHANGELOG.md` under `Unreleased`.
