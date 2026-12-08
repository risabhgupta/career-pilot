# Pipeline scripts (v0.6.0)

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
| `answers.py` | `answer-bank` | Use or hold a form answer. Classifies ID numbers, legal disclosures and conflict-style questions; `owner_default` honours a standing answer for conflict-style questions only. A pattern that names a country matches only a question that names the same country. `heard_about()` answers "How did you hear about us?" from the real source. |
| `policy.py` | `auto-apply-job-cycle` | Consent decisions (untick optional, tick required privacy, hold binding authorisations without a per-employer yes) and per-company limits from `application_policy.yaml`. |
| `inferred.py` | `auto-apply-job-cycle` | Ledger of inferred form answers with their basis. Refuses legal, ID, consent, pay and immigration topics. Groups unconfirmed answers into one report. |
| `ledger.py` | `auto-apply-job-cycle`, `job-digest` | Counts a submission only with `confirm:` and `shot:` evidence. Flags possible duplicates, companies at or over the cap and excluded companies. Read-only. |
| `followups.py` | `application-followup` | Draft a nudge only after the minimum quiet days. |

`scripts/publish_dashboard.py` (with `scripts/dashboard/`) builds and publishes the
static dashboard from the tracker and these queues. See `docs/dashboard.md`.

Run a script with `--help` for the arguments. Examples live in
`bots/career-pilot/config_examples/`.
