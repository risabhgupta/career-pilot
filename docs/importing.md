# Importing a bot into other agent frameworks

The examples use `job-search-manager`. Replace it with any bot id.

## Other AI Agents

- Create a bot and paste `bot.yaml > instructions` as its instructions.
- Add each `skills/<name>/` folder as a skill (its `SKILL.md` is already in the right format).
- Create one routine per `routines/*.yaml`: the schedule is `schedule.cron`
  in `schedule.timezone`, the prompt is `prompt`, and any `{{placeholders}}`
  are filled in.
- Connect the connectors listed in `connectors` (email, drive, calendar). The
  vault and browser are built in.

## Claude Code / Claude Agent SDK

- `CLAUDE.md` is a symlink to `AGENTS.md`.
- Copy or symlink the skills: `ln -s "$PWD/skills/"* ~/.claude/skills/` (or `.claude/skills/` in a project).
- System prompt: `bot.yaml > instructions` + `knowledge/guardrails.md`.
- Schedules: use cron or CI to run `claude -p "<routine prompt>"`.

## Cursor

- `.cursor/rules/career-pilot.mdc` is applied automatically. Cursor also reads `AGENTS.md`.
- Skills: put the `skills/` folders where your Cursor setup loads Agent Skills
  (for example `.cursor/skills/`), or reference the `SKILL.md` files from a rule.

## OpenAI Codex / Agents SDK

- Codex reads `AGENTS.md` natively.
- Agents SDK (Python):

```python
import yaml
from agents import Agent
bot = yaml.safe_load(open("bots/job-search-manager/bot.yaml"))
guard = open("bots/job-search-manager/knowledge/guardrails.md").read()
agent = Agent(name=bot["name"], instructions=bot["instructions"] + "\n\n" + guard, tools=[...])
```

Expose each skill either as instructions loaded on demand (read the `SKILL.md`
when its description matches) or as a tool that returns the skill body.

## CrewAI

```bash
python scripts/to_crewai.py bots/job-search-manager -o out/crewai
# out/crewai/agents.yaml (role/goal/backstory) and tasks.yaml (one task per routine)
```

## LangGraph / custom runtimes

- One graph per routine: `load_state → skill steps → write_state → report`.
- Use the routine `prompt` as the task. Make the bot instructions plus the
  guardrails the system message.
- The tool node maps the `connectors` ids to your tools.

## MCP

Connectors are capability ids, not server names. A typical mapping in
`.mcp.json` / `mcp.json`:

```json
{
  "mcpServers": {
    "email":        { "command": "<your gmail MCP server>" },
    "file_storage": { "command": "<your drive MCP server>" },
    "calendar":     { "command": "<your calendar MCP server>" }
  }
}
```

Keep credentials in environment variables or a secrets manager. Never put them in this repo.
