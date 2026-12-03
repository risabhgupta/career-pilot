---
name: interview-brief
description: >-
  Build a company and role interview brief from the posting text, the
  candidate's real skills and stories, and public notes passed in with URLs.
  Use before a screen or loop, or when the owner asks for a company brief.
  Does not invent headcount, funding, news or interviewer biographies, and
  does not start an assessment.
license: MIT
metadata:
  version: "1.0"
  bot: career-pilot
---

# Interview brief

`scripts/pipeline/brief.py` writes a brief the owner can read beside
`interview-prep-assistant`. It only rearranges what you pass in.

Save a JSON object with `company`, `role`, `jd`, `candidate_skills`,
optional `jd_skills`, `stories` (`id`, `skills`, `summary` from the owner's
notes) and `public_notes` (`url`, `text`). See
`bots/career-pilot/config_examples/interview_brief.example.json`.

```bash
python scripts/pipeline/brief.py local/interviews/briefs/example.json \
  --out local/interviews/briefs/example.md \
  --json-out local/interviews/briefs/example.out.json
```

## How to read it

- **Overlap** is a posting word that is also in `candidate_skills`. Safe to discuss.
- **Do not claim** is a posting word that is not in that list. Do not add it
  to a CV, a story or an answer.
- **Stories** are copied. If a summary is missing, leave the gap. Do not write a new one.
- **Public notes** are quotes with their URL. Do not paraphrase them into facts.
- **Not stated** (headcount, funding, revenue, news, interviewer biographies,
  culture) stays empty unless a note you passed in actually says it. Do not fill
  it from memory.
- If the posting mentions a take-home or online assessment, tell the owner.
  Do not open it.

Questions in the brief are questions, not findings. Salary figures do not
belong in this document. Pay research goes through `comp-offers`.
