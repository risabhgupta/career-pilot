#!/usr/bin/env python3
"""Company and role interview brief from the posting plus facts you pass in.

  python scripts/pipeline/brief.py brief.json --out brief.md --json-out brief.json

The brief quotes posting lines and public notes. It does not add headcount,
funding, news, or interviewer biographies. Skills in the posting that are not
on the candidate list are marked do-not-claim. Stories are copied from the
input, not rewritten.
"""
from __future__ import annotations

import argparse
import re

from pcommon import norm_text, read_json, write_json

# Words the gap check looks for. A hit means the posting text contains the
# word, not that the company uses it in production.
LEXICON = (
    "java", "python", "kotlin", "scala", "javascript", "typescript", "golang",
    "kafka", "kubernetes", "react", "postgres", "postgresql", "aws", "gcp", "azure",
    "spark", "flink", "redis", "grpc", "terraform",
)

NOT_STATED = (
    "headcount",
    "funding",
    "revenue",
    "recent news",
    "interviewer biographies",
    "team culture",
)


def _skills_in_text(text: str) -> list[str]:
    hay = norm_text(text)
    found = []
    for skill in LEXICON:
        if re.search(rf"\b{re.escape(skill)}\b", hay):
            found.append(skill)
    return found


def build_brief(payload: dict) -> dict:
    company = (payload.get("company") or "").strip()
    role = (payload.get("role") or "").strip()
    jd = payload.get("jd") or ""
    candidate = [norm_text(skill) for skill in (payload.get("candidate_skills") or []) if skill]
    posting_skills = _skills_in_text(jd)
    extra = [norm_text(skill) for skill in (payload.get("jd_skills") or []) if skill]
    asked = []
    for skill in posting_skills + extra:
        if skill and skill not in asked:
            asked.append(skill)
    overlap = [skill for skill in asked if skill in candidate]
    gaps = [skill for skill in asked if skill not in candidate]
    quotes = []
    for note in payload.get("public_notes") or []:
        url = (note.get("url") or "").strip()
        text = (note.get("text") or "").strip()
        if url.startswith("http") and text:
            quotes.append({"url": url, "text": text})
    stories = []
    hay = norm_text(jd)
    for story in payload.get("stories") or []:
        skills = [norm_text(skill) for skill in (story.get("skills") or [])]
        if skills and any(skill and skill in hay for skill in skills):
            stories.append({
                "id": story.get("id"),
                "summary": story.get("summary") or "",
                "skills": skills,
                "copied": True,
            })
    lines = [line.strip() for line in jd.splitlines() if line.strip()]
    quoted_jd = lines[:8]
    return {
        "company": company,
        "role": role,
        "posting_excerpt": quoted_jd,
        "overlap": overlap,
        "do_not_claim": gaps,
        "stories": stories,
        "public_notes": quotes,
        "not_stated": list(NOT_STATED),
        "assessment": {
            "mentioned": bool(re.search(r"take-home|online assessment|coding challenge", jd, re.I)),
            "do_not": ["start_assessment"],
        },
        "questions": [
            "What does the team expect in the first six months?",
            "Which part of the posting is the actual day-to-day work?",
            "How is the interview loop structured, and is any of it a take-home?",
        ],
    }


def render_md(brief: dict) -> str:
    company = brief.get("company") or "[company]"
    role = brief.get("role") or "[role]"
    lines = [f"# Interview brief: {company} — {role}", ""]
    lines += ["## From the posting", ""]
    if brief.get("posting_excerpt"):
        for line in brief["posting_excerpt"]:
            lines.append(f"- {line}")
    else:
        lines.append("- No posting text was passed in.")
    lines += ["", "## Overlap with the candidate skills you passed in", ""]
    lines += [f"- {skill}" for skill in brief.get("overlap") or []] or ["- None."]
    lines += ["", "## Do not claim", "", "These words are in the posting or jd_skills and not in the candidate skill list.", ""]
    lines += [f"- {skill}" for skill in brief.get("do_not_claim") or []] or ["- None."]
    lines += ["", "## Stories copied from the input", ""]
    if brief.get("stories"):
        for story in brief["stories"]:
            summary = story.get("summary") or "[no summary on the input]"
            lines.append(f"- {story.get('id')}: {summary}")
    else:
        lines.append("- None of the stories you passed in share a skill word with the posting.")
    lines += ["", "## Public notes (quoted, not rewritten)", ""]
    if brief.get("public_notes"):
        for note in brief["public_notes"]:
            lines.append(f"- {note['url']}: {note['text']}")
    else:
        lines.append("- None supplied.")
    lines += ["", "## Not stated in the sources you passed in", ""]
    for item in brief.get("not_stated") or []:
        lines.append(f"- {item}")
    lines += ["", "## Questions to ask", ""]
    for question in brief.get("questions") or []:
        lines.append(f"- {question}")
    if brief.get("assessment", {}).get("mentioned"):
        lines += [
            "",
            "## Assessment",
            "",
            "The posting mentions an assessment or take-home. Do not start it. The owner decides.",
        ]
    lines += ["", "Figures, headcount and news that are not in the sections above are not part of this brief.", ""]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("input")
    parser.add_argument("--out", required=True)
    parser.add_argument("--json-out")
    args = parser.parse_args(argv)
    from pathlib import Path
    brief = build_brief(read_json(args.input))
    Path(args.out).write_text(render_md(brief), encoding="utf-8")
    if args.json_out:
        write_json(args.json_out, brief)
    print(f"overlap={len(brief['overlap'])} gaps={len(brief['do_not_claim'])} -> {args.out}")


if __name__ == "__main__":
    main()
