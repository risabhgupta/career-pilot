# linkedin-job-manager

A generic LinkedIn and job-search manager bot.

| Piece | File |
|---|---|
| Persona, instructions, connectors | [bot.yaml](bot.yaml) |
| Safety rules (binding) | [knowledge/guardrails.md](knowledge/guardrails.md) |
| Where to find jobs: boards, ATS APIs, Gmail queries | [knowledge/source_registry.md](knowledge/source_registry.md) |
| Auto-apply every 2 hours | [routines/auto-apply-every-2h.yaml](routines/auto-apply-every-2h.yaml) |
| Morning digest 08:00 | [routines/morning-digest.yaml](routines/morning-digest.yaml) |
| Candidate data template | [templates/candidate_profile.example.yaml](templates/candidate_profile.example.yaml) |
| Answer bank template | [templates/answer_bank.example.md](templates/answer_bank.example.md) |
| Tracker template | [templates/tracker.example.md](templates/tracker.example.md) |

## Setup

1. Copy the three templates into `local/` (git-ignored) and fill them in, or
   let the agent run the `getting-started-job-assistant` skill, which
   interviews the owner and writes them.
2. Build the CV: `python skills/ats-cv-builder/scripts/build_cv.py local/candidate_profile.yaml -o local/cv/cv.docx --pdf`.
3. Register both routines with your scheduler and fill in their `parameters`.

## Lifecycle

```text
onboarding ──► CV build + ATS check ──► profile presence
                                   │
           every 2h: email sweep ► discover ► score ► apply ► track
           08:00:    tracker + email status ► digest doc ► short report
```
