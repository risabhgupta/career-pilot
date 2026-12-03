# Pipeline scripts (v0.5.0)

Deterministic helpers for the post-application loop. They read JSON or YAML
you already have and write proposals. They do not send mail, create calendar
events, open assessments, or call the network.

| Script | Skill | What it decides |
|---|---|---|
| `inbox.py` | `hiring-inbox` | Label a message and draft a reply (`send` is false). |
| `status.py` | `hiring-inbox` | Propose a tracker status and a calendar item. Does not edit the tracker. |
| `comp.py` | `comp-offers` | Whether an approved amount or work model may be typed on a form. |
| `offers.py` | `comp-offers` | Compare offer records. Missing pay is missing, not zero. |
| `handoff.py` | `owner-handoff` | Queue a blocked application with its URL. Refuses secrets. |
| `brief.py` | `interview-brief` | Brief from the posting and the facts you pass in. |
| `answers.py` | `answer-bank` | Use or hold a form answer. Conflict-style questions do not default to No. |
| `followups.py` | `application-followup` | Draft a nudge only after the minimum quiet days. |

Run a script with `--help` for the arguments. Examples live in
`bots/career-pilot/config_examples/`.
