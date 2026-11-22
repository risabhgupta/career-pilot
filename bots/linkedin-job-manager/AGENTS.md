# AGENTS.md (linkedin-job-manager)

Bot-scoped rules. These override the root `AGENTS.md` for this folder.

- `knowledge/guardrails.md` is binding for every action this bot takes.
- All user data comes from `local/` files made from `templates/`. If a
  required value is missing, ask the owner. Do not guess.
- When you edit a routine, keep `prompt` self-contained. A scheduler
  runs it with no chat history, so it must name the skill, the state paths
  and the reporting rules.
- When you change `knowledge/source_registry.md`, keep the "Checked <date>"
  line current and mark endpoints you verified as live-tested.
