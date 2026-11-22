# grok-bot

Portable, agent-agnostic definitions of AI assistant "bots": persona, skills,
scheduled routines, knowledge and templates, in plain Markdown, YAML and JSON
Schema. Any AI agent (Grok Bot, Claude Code, Cursor, Codex, OpenAI Agents SDK,
CrewAI, LangGraph or a custom runtime) can clone this repo and load a bot.

The first bot is **`linkedin-job-manager`**, a generic LinkedIn and
job-search manager. It optimises a CV and online profiles, builds ATS-safe
CVs, discovers fresh roles, runs auto-apply rounds, tracks application
status from email and sends a morning digest.

> This repository holds **no personal data**. A user's own facts (CV
> content, answers, salary, contact details) go into local files created from
> `templates/`. Those files are git-ignored by default; see
> [docs/privacy.md](docs/privacy.md).

## Quick start (humans)

```bash
git clone <this repo> grok-bot && cd grok-bot
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python scripts/validate.py          # schema + skill + privacy checks

# create your private, git-ignored working copies
cp bots/linkedin-job-manager/templates/candidate_profile.example.yaml local/candidate_profile.yaml
cp bots/linkedin-job-manager/templates/answer_bank.example.md       local/answer_bank.md
cp bots/linkedin-job-manager/templates/tracker.example.md           local/tracker.md

# build an ATS-safe CV from your profile
python skills/ats-cv-builder/scripts/build_cv.py local/candidate_profile.yaml -o local/cv.docx --pdf
```

## Quick start (AI agents)

Read [AGENTS.md](AGENTS.md) first, then [llms.txt](llms.txt) for an index.
In short:

1. Pick a bot under `bots/<slug>/` and read its `bot.yaml`. `instructions`
   is the system prompt; `skills` lists folders under `skills/`.
2. Load each skill's `SKILL.md` frontmatter at startup. Read the full body
   only when the task matches the `description` (progressive disclosure, per
   the [Agent Skills spec](https://agentskills.io/specification)).
3. Register `bots/<slug>/routines/*.yaml` with your scheduler. Fill in the
   `{{placeholders}}` from the user's local profile.
4. Follow `bots/<slug>/knowledge/guardrails.md` at all times.

## Layout

```text
.
├── AGENTS.md                  instructions for coding/AI agents working on or consuming this repo
├── llms.txt                   LLM-friendly index of every important file
├── bots/
│   └── linkedin-job-manager/
│       ├── bot.yaml           persona, instructions, connectors, skills, routines
│       ├── AGENTS.md          bot-scoped rules (nearest AGENTS.md wins)
│       ├── routines/          schedule + prompt templates (cron + IANA tz)
│       ├── knowledge/         durable docs: job-source registry, guardrails
│       └── templates/         candidate profile, answer bank, tracker examples
├── skills/                    Agent Skills (SKILL.md + YAML frontmatter), shared by bots
│   ├── auto-apply-job-cycle/
│   ├── getting-started-job-assistant/
│   ├── ats-cv-builder/        ATS rules + python-docx CV generator
│   ├── profile-presence/      LinkedIn / GitHub / Medium optimisation
│   └── job-digest/            daily application-status digest
├── schemas/                   JSON Schemas for bot.yaml, routine yaml, candidate profile
├── scripts/                   validate.py, pii_scan.py, to_crewai.py
├── docs/                      architecture, importing into other frameworks, privacy, safety
├── .github/workflows/ci.yml   validation, markdown lint, gitleaks secret scan
└── local/                     (git-ignored) your private data lives here
```

## Adding another bot

Copy `bots/linkedin-job-manager/` to `bots/<new-slug>/`, edit `bot.yaml`,
reuse or add skills under `skills/`, then run `python scripts/validate.py`.
See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE).
