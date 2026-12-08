#!/usr/bin/env python3
"""Submission ledger checks over the tracker table. Read-only.

  python scripts/pipeline/ledger.py check local/tracker.md --cap 3 \\
      --exclude "Example Corp" --exclude "Sample Labs"

Four checks, each reported as a list:

- proof:      a row counts as a submission only when its Evidence cell has
              confirmation text (`confirm: ...`) AND a screenshot reference
              (`shot: ...`). Anything else with a submitted-like status is
              "unproven" and is not counted.
- duplicates: two counted rows for the same company that share a requisition
              id, or the same normalised (company, title, city). Two runs can
              submit the same role; flag it for the owner, do not withdraw it.
- cap:        counted rows per company against the per-company cap.
- excluded:   counted rows for a company on the excluded list.

The ledger never edits the tracker and never changes a status.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from pcommon import fit_row_cells, norm_company, norm_text, split_markdown_row

NOT_SUBMITTED = {"needs owner", "backlog", "action needed", "skipped", "blocked", "not submitted"}

CONFIRM_RX = re.compile(r"confirm(?:ation)?\s*[:=]\s*\S", re.I)
SHOT_RX = re.compile(r"(?:shot|screenshot)\s*[:=]\s*\S", re.I)

REQ_RX = re.compile(
    r"(?:(?<![A-Za-z])(?:JR|R|REQ|JREQ|REF)[-_ ]?\d{4,}[A-Z]?(?![A-Za-z0-9])|/jobs?/(\d{4,})|/(\d{6,})(?:[/?#]|$)|\bgh[-_ ]?(\d{5,}))",
    re.I,
)


def parse_tracker(markdown: str) -> list[dict]:
    """Rows of the strict example tracker table, keyed by lower-cased header.

    Pipes inside a cell are ``\\|``. An unescaped pipe in the role title is
    folded back into Role when that is what puts Status back on a real status,
    so a backlog row is not read as submitted with a numeric status.
    """
    header = None
    rows = []
    for line in markdown.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = split_markdown_row(line)
        if header is not None:
            cells = fit_row_cells(header, cells)
        lowered = [c.lower() for c in cells]
        if header is None:
            if "company" in lowered and "role" in lowered and "status" in lowered:
                header = lowered
            continue
        if not cells or re.match(r"^:?-{2,}", cells[0]):
            continue
        row = dict(zip(header, cells))
        if row.get("company"):
            rows.append(row)
    return rows


def requisition_ids(*texts: str) -> set[str]:
    """Normalised requisition or job ids found in a URL or id cell (possibly several)."""
    found = set()
    for text in texts:
        for match in REQ_RX.finditer(text or ""):
            raw = next((g for g in match.groups() if g), None) or match.group(0)
            found.add(re.sub(r"[^a-z0-9]", "", raw.lower()))
    return found


def has_proof(evidence: str, require=("confirm", "shot")) -> bool:
    text = evidence or ""
    if "confirm" in require and not CONFIRM_RX.search(text):
        return False
    if "shot" in require and not SHOT_RX.search(text):
        return False
    return True


def is_submitted_like(status: str) -> bool:
    return (status or "").strip().lower() not in NOT_SUBMITTED and bool((status or "").strip())


def check(rows: list[dict], cap: int = 3, excluded=(), require=("confirm", "shot")) -> dict:
    counted, unproven = [], []
    for row in rows:
        if not is_submitted_like(row.get("status", "")):
            continue
        (counted if has_proof(row.get("evidence", ""), require) else unproven).append(row)

    groups: dict[tuple, list[dict]] = {}
    for row in counted:
        company = norm_company(row.get("company", ""))
        for req in sorted(requisition_ids(row.get("url / job id", ""), row.get("url", ""), row.get("job id", ""))):
            groups.setdefault((company, "req", req), []).append(row)
        key = (company, "title", norm_text(row.get("role", "")), norm_text(row.get("location", "")))
        groups.setdefault(key, []).append(row)
    duplicates, seen = [], set()
    for key, members in groups.items():
        if len(members) < 2:
            continue
        ident = tuple(sorted(id(m) for m in members))
        if ident in seen:
            continue
        seen.add(ident)
        duplicates.append({
            "company": members[0].get("company"),
            "basis": "requisition id" if key[1] == "req" else "company + title + city",
            "roles": [m.get("role") for m in members],
            "dates": [m.get("date") for m in members],
        })

    per_company: dict[str, list[dict]] = {}
    for row in counted:
        per_company.setdefault(norm_company(row.get("company", "")), []).append(row)
    cap_report = []
    for company, members in sorted(per_company.items()):
        if len(members) >= cap:
            cap_report.append({
                "company": members[0].get("company"),
                "used": len(members),
                "cap": cap,
                "state": "over" if len(members) > cap else "at_cap",
            })

    blocked = {norm_company(name) for name in excluded if name}
    excluded_hits = [
        {"company": row.get("company"), "role": row.get("role"), "date": row.get("date")}
        for row in counted if norm_company(row.get("company", "")) in blocked
    ]
    return {
        "counted": len(counted),
        "unproven": [{"company": r.get("company"), "role": r.get("role"), "status": r.get("status")} for r in unproven],
        "duplicates": duplicates,
        "cap": cap_report,
        "excluded": excluded_hits,
    }


def render(report: dict) -> str:
    lines = [f"counted submissions: {report['counted']}"]
    lines.append(f"unproven (status says submitted, no confirm + shot): {len(report['unproven'])}")
    for item in report["unproven"]:
        lines.append(f"  - {item['company']} / {item['role']} ({item['status']})")
    lines.append(f"possible duplicates: {len(report['duplicates'])}")
    for item in report["duplicates"]:
        lines.append(f"  - {item['company']}: {', '.join(map(str, item['roles']))} (same {item['basis']})")
    lines.append(f"companies at or over the cap: {len(report['cap'])}")
    for item in report["cap"]:
        lines.append(f"  - {item['company']}: {item['used']}/{item['cap']} ({item['state']})")
    lines.append(f"excluded companies with a submission: {len(report['excluded'])}")
    for item in report["excluded"]:
        lines.append(f"  - {item['company']} / {item['role']} ({item['date']})")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    chk = sub.add_parser("check")
    chk.add_argument("tracker")
    chk.add_argument("--cap", type=int, default=3)
    chk.add_argument("--exclude", action="append", default=[])
    chk.add_argument("--require", default="confirm,shot", help="comma list of confirm, shot (default both)")
    chk.add_argument("--json", action="store_true")
    chk.add_argument("--strict", action="store_true", help="exit 2 when any finding exists")
    args = parser.parse_args(argv)
    rows = parse_tracker(Path(args.tracker).read_text(encoding="utf-8"))
    require = tuple(x.strip() for x in args.require.split(",") if x.strip())
    report = check(rows, cap=args.cap, excluded=args.exclude, require=require)
    print(json.dumps(report, indent=2) if args.json else render(report))
    findings = report["unproven"] or report["duplicates"] or report["excluded"] or any(
        c["state"] == "over" for c in report["cap"])
    return 2 if (args.strict and findings) else 0


if __name__ == "__main__":
    sys.exit(main())
