#!/usr/bin/env python3
"""Application follow-up cadence. Drafts only, and not before the minimum days.

  python scripts/pipeline/followups.py rows.json --today 2026-12-03 --min-days 7 --max-touches 2 --out plan.json

A row is due only when it is Submitted or Acknowledged, the last touch is at
least min-days ago, and fewer than max-touches drafts have already been made.
Rejections, withdrawals, offers, interviews, assessments and owner-blocked
rows are not nudged. Missing dates are not guessed.
"""
from __future__ import annotations

import argparse

from pcommon import parse_iso_date, read_json, write_json


def bucket(status: str) -> str:
    text = (status or "").lower().strip()
    if text.startswith("reject") or "rejected" in text:
        return "rejected"
    if "withdraw" in text:
        return "withdrawn"
    if "negotiat" in text or text.startswith("offer"):
        return "offer"
    if "interview" in text:
        return "interview"
    if "assessment" in text:
        return "assessment"
    if "acknowledg" in text:
        return "acknowledged"
    if text.startswith("submitted"):
        return "submitted"
    if "needs owner" in text or "action needed" in text:
        return "blocked"
    if "backlog" in text:
        return "backlog"
    return "other"


def _draft(row) -> dict:
    company = row.get("company") or "[company]"
    role = row.get("role") or "[role]"
    submitted = row.get("submitted") or "[date]"
    text = "\n".join([
        "Hello,",
        "",
        f"I applied for the {role} role at {company} on {submitted}.",
        "I am still interested and would be glad to know if the application is in review.",
        "",
        "[owner name]",
        "",
        "[draft only — do not send until the owner approves this exact text]",
    ])
    return {"send": False, "text": text}


def plan_row(row: dict, today, min_days: int = 7, max_touches: int = 2) -> dict:
    kind = bucket(row.get("status", ""))
    base = {
        "company": row.get("company"),
        "role": row.get("role"),
        "status": row.get("status"),
        "bucket": kind,
    }
    if kind in {"rejected", "withdrawn", "offer"}:
        return {**base, "action": "skip", "reason": "closed", "draft": None}
    if kind in {"interview", "assessment"}:
        return {**base, "action": "skip", "reason": "live_process", "draft": None}
    if kind == "blocked":
        return {**base, "action": "skip", "reason": "owner_queue", "draft": None}
    if kind in {"backlog", "other"}:
        return {**base, "action": "skip", "reason": "not_a_submitted_application", "draft": None}
    submitted = parse_iso_date(row.get("submitted"))
    if submitted is None:
        return {**base, "action": "skip", "reason": "no_date", "draft": None}
    last = parse_iso_date(row.get("last_touch")) or submitted
    touches = int(row.get("touches") or 0)
    days = (today - last).days
    if days < min_days:
        return {**base, "action": "wait", "reason": "under_min_days", "days_since_touch": days, "draft": None}
    if touches >= max_touches:
        return {**base, "action": "stop", "reason": "max_touches", "days_since_touch": days, "draft": None}
    return {
        **base,
        "action": "draft",
        "reason": "due",
        "days_since_touch": days,
        "draft": _draft(row),
    }


def plan(rows, today, min_days=7, max_touches=2):
    return [plan_row(row, today, min_days, max_touches) for row in rows]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("rows")
    parser.add_argument("--today", required=True, help="ISO date the plan is for")
    parser.add_argument("--min-days", type=int, default=7)
    parser.add_argument("--max-touches", type=int, default=2)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    today = parse_iso_date(args.today)
    if today is None:
        raise SystemExit("today must be an ISO date")
    payload = read_json(args.rows)
    rows = payload["rows"] if isinstance(payload, dict) and "rows" in payload else payload
    result = plan(rows, today, args.min_days, args.max_touches)
    write_json(args.out, {"today": today.isoformat(), "min_days": args.min_days, "plans": result})
    due = sum(1 for item in result if item["action"] == "draft")
    print(f"rows={len(result)} due={due} -> {args.out}")


if __name__ == "__main__":
    main()
