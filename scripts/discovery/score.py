#!/usr/bin/env python3
"""Score candidate roles 0-100 with the auto-apply rubric (apply >= 70, backlog 55-69, drop < 55).

  python scripts/discovery/score.py new.json --criteria local/search_criteria.yaml \
      --skills "java,kafka,distributed systems,payments" --location-priority "London,Singapore,Bengaluru" \
      --out scored.json

Rubric: must-have skills found in the posting text (40), seniority fit (20), domain fit (15),
location priority (10), freshness (10: <24 h 10, <72 h 7, <7 d 4), sponsorship stated (5).
It scores only what the posting text says. The pre-flight checks (sponsorship refusals, years of
experience, hard requirements, truthful-fill check) in skills/auto-apply-job-cycle still apply.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import load_criteria  # noqa: E402

SPONSOR_YES = re.compile(r"visa sponsorship|we sponsor|relocation (support|assistance|package)|sponsorship (is )?available", re.I)
SPONSOR_NO = re.compile(r"no (visa )?sponsorship|unable to sponsor|cannot sponsor|must (already )?have the right to work|"
                        r"without (the need for )?sponsorship", re.I)


def score(role: dict, skills: list[str], domains: list[str], loc_priority: list[str], crit: dict) -> dict:
    text = " ".join(str(role.get(k) or "") for k in ("title", "content", "location")).lower()
    reasons, missing = [], []
    hit = [s for s in skills if s.lower() in text]
    missing = [s for s in skills if s.lower() not in text]
    s_skill = round(40 * len(hit) / len(skills)) if skills else 20
    reasons.append(f"skills {len(hit)}/{len(skills)}")
    s_sen = 20 if crit["_seniority"].search(role.get("title", "")) else 0
    s_dom = round(15 * (sum(d.lower() in text for d in domains) / len(domains))) if domains else 8
    loc = (role.get("location") or "").lower()
    s_loc = 0
    for i, place in enumerate(loc_priority):
        if place.lower() in loc:
            s_loc = max(3, 10 - 3 * i)
            reasons.append(f"location priority #{i + 1}")
            break
    h = role.get("age_hours")
    s_fresh = 0 if h is None else 10 if h < 24 else 7 if h < 72 else 4 if h < 168 else 0
    s_spon = 5 if SPONSOR_YES.search(text) else 0
    refuses = bool(SPONSOR_NO.search(text))
    total = s_skill + s_sen + s_dom + s_loc + s_fresh + s_spon
    verdict = "apply" if total >= 70 else "backlog" if total >= 55 else "drop"
    return {**role, "score": total, "verdict": verdict, "missing_skills": missing[:8],
            "reasons": reasons, "sponsorship_refused_in_text": refuses}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("--criteria")
    ap.add_argument("--skills", default="", help="comma-separated must-have skills that are TRUE for the candidate")
    ap.add_argument("--domains", default="", help="comma-separated domain keywords")
    ap.add_argument("--location-priority", default="", help="comma-separated places, best first")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    crit = load_criteria(a.criteria)
    split = lambda s: [x.strip() for x in s.split(",") if x.strip()]
    data = json.loads(Path(a.input).read_text(encoding="utf-8"))
    roles = data["matches"] if isinstance(data, dict) else data
    scored = sorted((score(r, split(a.skills), split(a.domains), split(a.location_priority), crit) for r in roles),
                    key=lambda r: -r["score"])
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(scored, indent=1), encoding="utf-8")
    counts = {v: sum(r["verdict"] == v for r in scored) for v in ("apply", "backlog", "drop")}
    print(f"scored={len(scored)} {counts} -> {a.out}")


if __name__ == "__main__":
    main()
