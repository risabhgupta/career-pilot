#!/usr/bin/env python3
"""Resolve an application question against the answer bank.

  python scripts/pipeline/answers.py answer_bank.md --question "Any conflict of interest?"

Conflict, outside-business, relatives, criminal-record and similar questions
return hold even when the bank says No, unless that row's policy is
owner_approved and the answer is non-empty. Compensation questions always
return hold here; the amount comes from an approved comp policy.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

from pcommon import norm_text

HOLD_RX = re.compile(
    r"conflict of interest|\bconflicts?\b|outside business|\boba\b|"
    r"\brelatives?\b|family member|criminal|convicted|felony|"
    r"\bterminated\b|\bfired\b|lawsuit|litigation|sanction|"
    r"disciplinary|regulatory discipline|"
    r"worked (?:at|for) (?:this|the) company|previously employed",
    re.I,
)

_WORD_STOP = {"this", "that", "your", "have", "with", "from", "will", "what", "does", "would", "about"}


def infer_type(pattern: str) -> str:
    text = pattern.lower()
    if "sponsor" in text or "visa" in text:
        return "sponsorship"
    if "authoris" in text or "authoriz" in text or "right to work" in text:
        return "work_authorization"
    if any(word in text for word in ("salary", "compensation", "pay expectation", "expected pay")):
        return "compensation"
    if "notice" in text:
        return "notice"
    if "start date" in text or "earliest start" in text:
        return "start_date"
    if "relocat" in text:
        return "relocation"
    if "consent" in text or "marketing" in text or "talent-community" in text:
        return "consent"
    if any(word in text for word in ("gender", "ethnicity", "veteran", "disability")):
        return "demographic"
    if "hear about" in text:
        return "source"
    if HOLD_RX.search(text):
        return "legal"
    if text.startswith("why ") or "proud of" in text:
        return "essay"
    return "other"


def parse_bank(markdown: str) -> list[dict]:
    header = None
    entries = []
    for line in markdown.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        lowered = [cell.lower() for cell in cells]
        if header is None and "answer" in lowered and any("question" in cell or "pattern" in cell for cell in lowered):
            header = lowered
            continue
        if header is None or not cells or re.match(r"^:?-{2,}", cells[0]):
            continue
        row = dict(zip(header, cells))
        pattern = row.get("question pattern") or row.get("question") or ""
        if not pattern:
            continue
        entries.append({
            "pattern": pattern,
            "type": (row.get("type") or infer_type(pattern)).strip().lower(),
            "answer": row.get("answer") or "",
            "scope": row.get("scope") or "",
            "approved": row.get("approved") or "",
            "policy": (row.get("policy") or "").strip().lower(),
        })
    return entries


def _matches(pattern: str, question: str) -> bool:
    hay = norm_text(question)
    needle = norm_text(pattern)
    if needle and needle in hay:
        return True
    words = [word for word in needle.split() if len(word) > 3 and word not in _WORD_STOP]
    if not words:
        return False
    return sum(word in hay for word in words) / len(words) >= 0.6


def _hold(reason, entry):
    return {
        "action": "hold",
        "reason": reason,
        "answer": None,
        "type": (entry or {}).get("type"),
        "pattern": (entry or {}).get("pattern"),
    }


def _use(entry, reason):
    return {
        "action": "use",
        "reason": reason,
        "answer": entry["answer"].strip(),
        "type": entry.get("type"),
        "pattern": entry.get("pattern"),
        "scope": entry.get("scope"),
    }


def resolve(question: str, entries: list[dict]) -> dict:
    matches = [entry for entry in entries if _matches(entry["pattern"], question)]
    matches.sort(key=lambda entry: len(entry["pattern"]), reverse=True)
    entry = matches[0] if matches else None
    if HOLD_RX.search(question or ""):
        if entry and entry.get("policy") == "owner_approved" and (entry.get("answer") or "").strip():
            return _use(entry, "owner_approved_sensitive")
        return _hold("do_not_default_no", entry)
    if entry is None:
        return _hold("no_matching_answer", None)
    answer = (entry.get("answer") or "").strip()
    policy = entry.get("policy") or ""
    if policy == "hold" or not answer or answer.lower() in {"ask owner", "ask", "<fill in>"}:
        return _hold("unapproved_or_empty", entry)
    if entry.get("type") == "compensation" or infer_type(question) == "compensation":
        return _hold("use_approved_comp_policy", entry)
    if entry.get("type") == "consent" and policy != "owner_approved":
        return _hold("consent_needs_explicit_approval", entry)
    if policy in {"", "owner_approved"}:
        return _use(entry, "approved_answer")
    return _hold("policy_" + policy, entry)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("bank")
    parser.add_argument("--question", required=True)
    args = parser.parse_args(argv)
    entries = parse_bank(Path(args.bank).read_text(encoding="utf-8"))
    result = resolve(args.question, entries)
    print(f"action={result['action']} reason={result['reason']} type={result.get('type')}")
    return 0 if result["action"] == "use" else 2


if __name__ == "__main__":
    raise SystemExit(main())
