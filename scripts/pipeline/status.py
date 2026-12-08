#!/usr/bin/env python3
"""Propose tracker updates and calendar items from classified hiring mail.

  python scripts/pipeline/status.py triaged.json --tracker local/tracker.md --out updates.json

Does not edit the tracker and does not create calendar events. A proposal is
emitted only when the company matches a row. Ambiguous company matches are
listed as unmatched. Rejection moves a live row to Rejected. A later
acknowledgement does not downgrade an interview, assessment or offer.
Withdrawn is left as the owner set it.
"""
from __future__ import annotations

import argparse
import re

from pcommon import company_in_text, fit_row_cells, norm_text, read_json, split_markdown_row, write_json

# Higher rank wins. Rejection outranks live stages. Withdrawn is sticky.
RANK = {
    "backlog": 0,
    "submitted": 5,
    "acknowledged": 10,
    "assessment": 20,
    "interview": 30,
    "offer": 40,
    "negotiating": 45,
    "rejection": 90,
    "withdrawn": 95,
}

LABEL_STAGE = {
    "acknowledgement": "acknowledged",
    "online_assessment": "assessment",
    "interview": "interview",
    "offer": "offer",
    "rejection": "rejection",
}

STATUS_TEXT = {
    "acknowledged": "Acknowledged",
    "interview": "Interview invite",
    "offer": "Offer",
    "rejection": "Rejected",
}

_ROLE_STOP = {
    "senior", "staff", "lead", "junior", "principal", "engineer", "engineering",
    "the", "and", "for", "with", "role",
}


def stage_of(status: str) -> str:
    text = (status or "").lower()
    if "withdraw" in text:
        return "withdrawn"
    if "reject" in text:
        return "rejection"
    if "negotiat" in text:
        return "negotiating"
    if text.startswith("offer") or " offer" in text:
        return "offer"
    if "interview" in text:
        return "interview"
    if "assessment" in text:
        return "assessment"
    if "acknowledg" in text:
        return "acknowledged"
    if "submitted" in text:
        return "submitted"
    if "backlog" in text:
        return "backlog"
    return "other"


def parse_tracker(markdown: str) -> list[dict]:
    header = None
    rows = []
    for line in markdown.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = split_markdown_row(line)
        if header is not None:
            cells = fit_row_cells(header, cells)
        if header is None and "company" in [c.lower() for c in cells] and "status" in [c.lower() for c in cells]:
            header = [c.lower() for c in cells]
            continue
        if header is None or not cells or re.match(r"^:?-{2,}", cells[0]):
            continue
        raw = dict(zip(header, cells))
        rows.append({
            "date": raw.get("date", ""),
            "company": raw.get("company", ""),
            "role": raw.get("role", ""),
            "status": raw.get("status", ""),
            "url": raw.get("url / job id") or raw.get("url") or "",
            "evidence": raw.get("evidence", ""),
        })
    return rows


def _role_score(role: str, text: str) -> float:
    tokens = [tok for tok in norm_text(role).split() if tok not in _ROLE_STOP and len(tok) > 2]
    if not tokens:
        return 0.0
    hay = norm_text(text)
    return sum(1 for tok in tokens if tok in hay) / len(tokens)


def _strong_key(row, text: str) -> bool:
    url = row.get("url") or ""
    return bool(url.startswith("http") and url in text)


def match_row(message: dict, rows: list[dict]):
    text = "\n".join(str(message.get(key) or "") for key in ("subject", "body", "from"))
    hits = [row for row in rows if company_in_text(row.get("company", ""), text) or _strong_key(row, text)]
    if not hits:
        return None, "no_company_match"
    keyed = [row for row in hits if _strong_key(row, text)]
    if len(keyed) == 1:
        return keyed[0], "url"
    pool = keyed or hits
    if len(pool) == 1:
        return pool[0], "company"
    scored = [( _role_score(row.get("role", ""), text), row) for row in pool]
    scored.sort(key=lambda item: item[0], reverse=True)
    if scored[0][0] >= 0.5 and (len(scored) == 1 or scored[0][0] > scored[1][0]):
        return scored[0][1], "role"
    return None, "ambiguous_company"


def _status_text(stage: str, message: dict) -> str:
    if stage == "assessment":
        when = (message.get("deadline") or {}) or {}
        day = when.get("date")
        return f"Assessment due {day}" if day else "Assessment due (date unknown)"
    return STATUS_TEXT[stage]


def _snippet(message: dict) -> str:
    body = message.get("body") or message.get("subject") or ""
    body = re.sub(r"\s+", " ", body).strip()
    return body[:180]


def propose(messages: list[dict], rows: list[dict]) -> dict:
    updates, unchanged, unmatched, calendar = [], [], [], []
    for message in messages:
        label = message.get("label")
        if label not in LABEL_STAGE:
            continue
        row, how = match_row(message, rows)
        if row is None:
            unmatched.append({
                "id": message.get("id"),
                "label": label,
                "subject": message.get("subject"),
                "reason": how,
            })
            continue
        new_stage = LABEL_STAGE[label]
        current = stage_of(row.get("status", ""))
        if current != "withdrawn" and label == "online_assessment":
            calendar.append({
                "kind": "assessment_deadline",
                "summary": f"Assessment deadline: {row.get('company')} — {row.get('role')}",
                "date": (message.get("deadline") or {}).get("date"),
                "create_event": False,
                "do_not": ["start_assessment", "open_assessment_link"],
            })
        elif current != "withdrawn" and label == "interview":
            calendar.append({
                "kind": "interview",
                "summary": f"Interview: {row.get('company')} — {row.get('role')}",
                "date": (message.get("deadline") or {}).get("date"),
                "when_text": message.get("when_text"),
                "create_event": False,
                "do_not": ["accept_invite", "decline_invite", "book_time"],
            })
        if current == "withdrawn" or (new_stage != "rejection" and RANK[new_stage] <= RANK.get(current, 0)):
            unchanged.append({
                "id": message.get("id"),
                "company": row.get("company"),
                "role": row.get("role"),
                "status": row.get("status"),
                "reason": "keep_current",
            })
            continue
        proposed = _status_text(new_stage, message)
        updates.append({
            "id": message.get("id"),
            "company": row.get("company"),
            "role": row.get("role"),
            "url": row.get("url"),
            "from_status": row.get("status"),
            "to_status": proposed,
            "match": how,
            "evidence": _snippet(message),
            "apply_to_file": False,
        })
    return {
        "updates": updates,
        "unchanged": unchanged,
        "unmatched": unmatched,
        "calendar": calendar,
        "tracker_edited": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("triaged")
    parser.add_argument("--tracker", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    payload = read_json(args.triaged)
    messages = payload["messages"] if isinstance(payload, dict) and "messages" in payload else payload
    from pathlib import Path
    rows = parse_tracker(Path(args.tracker).read_text(encoding="utf-8"))
    result = propose(messages, rows)
    write_json(args.out, result)
    print(
        f"updates={len(result['updates'])} unmatched={len(result['unmatched'])} "
        f"calendar={len(result['calendar'])} -> {args.out}"
    )


if __name__ == "__main__":
    main()
