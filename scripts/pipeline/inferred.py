#!/usr/bin/env python3
"""Ledger of answers the assistant inferred when `unknown_question_policy` is
`infer_and_report`. The application is never held on a new question; the
inference is recorded and reported afterwards so the owner can confirm or fix it.

  python scripts/pipeline/inferred.py record local/inferred.yaml \\
      --company "Example Corp" --role "Senior Backend Engineer" \\
      --question "Which source best describes how you found us?" \\
      --answer "Careers site" --basis "Found on the employer's own board" \\
      --out local/inferred.yaml
  python scripts/pipeline/inferred.py report local/inferred.yaml

Never inferred (record refuses, caller must hold or ask the owner instead):
legal and criminal-record or credit declarations, ID numbers, consents and
arbitration/NDA/background-check authorisations, salary and notice figures
outside approved values, and anything that would create a new fact. `basis`
is required: the CV fact, approved answer or page text the answer rests on.
"""
from __future__ import annotations

import argparse
import hashlib
import re
from datetime import date

from answers import classify_question
from pcommon import dump_yaml, load_yaml

NEVER_RX = re.compile(
    r"consent|authori[sz]|arbitration|non-?disclosure|\bnda\b|background check|"
    r"salary|compensation|expected pay|notice period|"
    r"immigration|visa|sponsor|right to work|work permit|"
    r"disabilit|ethnic|gender|veteran",
    re.I,
)


def refuse_reason(question: str) -> str | None:
    qclass = classify_question(question)
    if qclass:
        return f"{qclass}_never_inferred"
    if NEVER_RX.search(question or ""):
        return "consent_pay_or_immigration_never_inferred"
    return None


def record(ledger: dict | None, item: dict, today: date | None = None) -> dict:
    question = (item.get("question") or "").strip()
    answer = (item.get("answer") or "").strip()
    basis = (item.get("basis") or "").strip()
    if not question or not answer:
        raise ValueError("an inferred answer needs a question and an answer")
    if not basis:
        raise ValueError("an inferred answer needs a basis (the fact it rests on)")
    reason = refuse_reason(question)
    if reason:
        raise ValueError(reason)
    ledger = ledger or {"schema_version": "1.0", "items": []}
    items = ledger.setdefault("items", [])
    ident = hashlib.sha256(
        f"{item.get('company', '')}|{item.get('role', '')}|{question}".lower().encode()).hexdigest()[:12]
    for existing in items:
        if existing["id"] == ident:
            existing.update({"answer": answer, "basis": basis})
            return ledger
    items.append({
        "id": ident,
        "company": item.get("company") or "",
        "role": item.get("role") or "",
        "question": question,
        "answer": answer,
        "basis": basis,
        "recorded": (today or date.today()).isoformat(),
        "status": "unconfirmed",
    })
    return ledger


def confirm(ledger: dict, ident: str, corrected: str | None = None) -> dict:
    for item in ledger.get("items", []):
        if item["id"] == ident:
            if corrected:
                item["answer"] = corrected.strip()
                item["status"] = "corrected"
            else:
                item["status"] = "confirmed"
            return ledger
    raise KeyError(ident)


def unconfirmed(ledger: dict | None) -> list[dict]:
    return [i for i in (ledger or {}).get("items", []) if i.get("status") == "unconfirmed"]


def render(ledger: dict | None) -> str:
    items = unconfirmed(ledger)
    lines = ["# Inferred answers to confirm", ""]
    if not items:
        return "\n".join(lines + ["Nothing to confirm.", ""])
    by_company: dict[str, list[dict]] = {}
    for item in items:
        by_company.setdefault(item["company"] or "Unknown company", []).append(item)
    for company, group in by_company.items():
        lines.append(f"## {company}")
        lines.append("")
        for item in group:
            lines.append(f"- `{item['id']}` {item['question']} -> **{item['answer']}** (basis: {item['basis']})")
        lines.append("")
    return "\n".join(lines)


def main(argv=None):
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    rec = sub.add_parser("record")
    rec.add_argument("ledger")
    for name in ("company", "role", "question", "answer", "basis"):
        rec.add_argument(f"--{name}", default="")
    rec.add_argument("--out", required=True)
    con = sub.add_parser("confirm")
    con.add_argument("ledger")
    con.add_argument("--id", required=True)
    con.add_argument("--corrected", default=None)
    con.add_argument("--out", required=True)
    rep = sub.add_parser("report")
    rep.add_argument("ledger")
    args = parser.parse_args(argv)
    path = Path(args.ledger)
    ledger = load_yaml(path) if path.exists() else {"schema_version": "1.0", "items": []}
    if args.cmd == "report":
        print(render(ledger))
        return 0
    if args.cmd == "confirm":
        dump_yaml(args.out, confirm(ledger, args.id, args.corrected))
        print(f"unconfirmed={len(unconfirmed(ledger))} -> {args.out}")
        return 0
    try:
        updated = record(ledger, vars(args))
    except ValueError as err:
        print(f"refused: {err}")
        return 2
    dump_yaml(args.out, updated)
    print(f"unconfirmed={len(unconfirmed(updated))} -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
