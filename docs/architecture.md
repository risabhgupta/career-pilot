# Architecture

## Concepts

| Concept | File | Standard it follows |
|---|---|---|
| **Bot** | `bots/<id>/bot.yaml` | Own schema (`schemas/bot.schema.json`). `persona` maps 1:1 to CrewAI `role/goal/backstory`; `instructions` is a system prompt usable by any SDK |
| **Skill** | `skills/<name>/SKILL.md` (+ `scripts/`, `references/`) | [Agent Skills spec](https://agentskills.io/specification): YAML frontmatter `name` + `description`, progressive disclosure |
| **Routine** | `bots/<id>/routines/*.yaml` | Own schema (`schemas/routine.schema.json`): 5-field cron + IANA tz + self-contained prompt |
| **Knowledge** | `bots/<id>/knowledge/*.md` | Plain Markdown, read in full when the bot loads |
| **Template** | `bots/<id>/templates/*` | Example shapes for user data. Real copies live in git-ignored `local/` |
| **Agent guidance** | `AGENTS.md` (root + nested), `.cursor/rules/*.mdc`, `CLAUDE.md` → `AGENTS.md` | [agents.md](https://agents.md) convention; nearest file wins |
| **Index** | `llms.txt` | [llms.txt](https://llmstxt.org) convention |

## Separation of concerns

```text
 definition (this repo, shareable)        data (local/, private, never committed)
 ───────────────────────────────          ─────────────────────────────────────────
 bot.yaml  ── instructions, wiring        candidate_profile.yaml   facts about the owner
 skills/   ── how to do a task            answer_bank.md           approved form answers + scope
 routines/ ── when + what prompt          tracker.md, jobs/*       state written by routines
 knowledge/ ─ rules, source registry      cv/                      generated CVs
```

The definitions use `{{placeholders}}` (snake_case). The runtime resolves
them from `bot.yaml > parameters`, the routine's `parameters` and the user's
local profile.

## Runtime contract (any agent)

1. Load `bot.yaml`: the instructions become the system prompt, and the
   skills' frontmatter goes into the tool or skill index.
2. Map `connectors[].id` to native tools:
   `email`, `calendar`, `file_storage`, `browser`, `vault`, `web_search`, `http`, `messaging`, `code_host`, `shell`.
3. Register each routine with a scheduler (cron + timezone + jitter). Each run
   is a fresh session with the routine `prompt`, plus the bot instructions
   and the guardrails.
4. State persists only in the `local/` paths listed in `bot.yaml > state`.

## Validation

`scripts/validate.py` checks the schemas, the skill frontmatter rules (name
format, name matches folder, description length), cross-references (skills,
routine and knowledge paths), placeholder declarations and the personal-data
scan. CI also runs gitleaks and markdownlint.

## Scripts

`scripts/discovery/` holds small, read-only helpers that skills call: ATS sweeps, the
LinkedIn guest-search reader, Workday CXS, Arbeitnow, dedupe and scoring. They take
their criteria from `local/search_criteria.yaml` and board lists from
`local/jobs/boards.json` (examples in `bots/career-pilot/config_examples/`), write JSON,
and never use credentials. `skills/analytics-optimizer/` holds the tracker adapter and the
per-company check; `scripts/analytics_engine.py` computes the metrics.

`scripts/pipeline/` holds the v0.5.0 and v0.6.0 helpers: inbox labels, tracker
proposals, comp-policy gate, offer comparison, owner handoff, interview briefs,
answer-bank checks (with ID, legal and conflict classes), consent policy,
inferred-answer ledger, submission ledger (proof, duplicates, caps) and follow-up
cadence. They are deterministic and offline. Drafts set `send` to false. See
`scripts/pipeline/README.md`.

`scripts/publish_dashboard.py` and `scripts/dashboard/` build a static, multi-tab,
`noindex` dashboard from the tracker and the queues, behind a privacy guard, and
can publish it to any GitHub Pages repository. See `docs/dashboard.md`.

## Routine lifecycle

1. The scheduler fires a routine and passes its `prompt` plus filled parameters.
2. The agent takes the overlap lock (stale after 3 hours), loads the named skill and runs it.
3. State goes to `local/jobs/` (`seen.jsonl`, `backlog.md`, `boards.json`, `rotation.json`);
   statuses go to the tracker only from evidence.
4. The agent reports short, with action items first, then releases the lock, also on failure.
