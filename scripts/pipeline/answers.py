#!/usr/bin/env python3
"""Resolve an application question against the answer bank.

  python scripts/pipeline/answers.py answer_bank.md --question "Any conflict of interest?"

Question classes (v0.6.0):

- legal disclosure (criminal record, credit events such as CCJ / IVA /
  bankruptcy / debt management, regulatory discipline, dismissal, lawsuits,
  sanctions): never guessed. Held unless the owner stored an answer on a row
  whose policy is owner_approved.
- conflict-style (conflict of interest, outside business, relatives, public
  official, competing business, directorships, "worked here before"): held
  unless the row policy is owner_approved, or owner_default. owner_default is
  the owner's standing policy for these questions across employers (for
  example "No"). It never applies to legal disclosures.
- ID numbers (PAN, Aadhaar, passport, SSN and similar): never taken from the
  bank. The owner supplies one per application; the result names the handoff
  kind so the application can be queued.
- Compensation questions always return hold here; the amount comes from an
  approved comp policy.

`heard_about()` answers "How did you hear about us?" from the real source.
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

LEGAL_RX = re.compile(
    r"criminal|convicted|conviction|felony|\bccj\b|county court judg|\biva\b|"
    r"individual voluntary arrangement|bankrupt|insolven|debt management|"
    r"credit (?:event|history|default|problem)|adverse credit|"
    r"regulatory|disciplinary|sanction|"
    r"\bterminated\b|\bfired\b|\bdismissed\b|lawsuit|litigation",
    re.I,
)

CONFLICT_RX = re.compile(
    r"conflict of interest|\bconflicts?\b|outside business|\boba\b|"
    r"\brelatives?\b|family member|"
    r"government official|public official|public[- ]sector employee|politically exposed|"
    r"competing business|competitor|\bdirector of\b|"
    r"worked (?:at|for) (?:this|the) company|previously employed",
    re.I,
)

ID_NUMBER_RX = re.compile(
    r"aadhaar|aadhar|\bssn\b|social security (?:number|no)|national insurance (?:number|no)|"
    r"passport (?:number|no\b)|tax (?:id|identification)|national (?:id|identity) (?:number|card)|"
    r"driving licen[cs]e (?:number|no\b)",
    re.I,
)
ID_NUMBER_CS_RX = re.compile(r"\bPAN\b")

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
    if ID_NUMBER_RX.search(text) or ID_NUMBER_CS_RX.search(pattern):
        return "id_number"
    if HOLD_RX.search(text) or LEGAL_RX.search(text) or CONFLICT_RX.search(text):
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


def classify_question(question: str) -> str | None:
    """id_number, legal_disclosure, conflict or None. ID numbers win, then legal, then conflict."""
    text = question or ""
    if ID_NUMBER_RX.search(text) or ID_NUMBER_CS_RX.search(text):
        return "id_number"
    if LEGAL_RX.search(text):
        return "legal_disclosure"
    if CONFLICT_RX.search(text) or HOLD_RX.search(text):
        return "conflict"
    return None


HANDOFF_KIND = {"id_number": "id_number", "legal_disclosure": "legal_disclosure", "conflict": "unknown_question"}


def _hold(reason, entry, qclass=None):
    result = {
        "action": "hold",
        "reason": reason,
        "answer": None,
        "type": (entry or {}).get("type"),
        "pattern": (entry or {}).get("pattern"),
    }
    if qclass:
        result["class"] = qclass
        result["handoff_kind"] = HANDOFF_KIND[qclass]
    return result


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
    qclass = classify_question(question)
    if qclass == "id_number":
        return _hold("id_number_owner_supplies_per_application", entry, qclass)
    if qclass:
        has_answer = bool(entry and (entry.get("answer") or "").strip())
        policy = (entry or {}).get("policy")
        if has_answer and policy == "owner_approved":
            return _use(entry, "owner_approved_sensitive")
        if has_answer and policy == "owner_default" and qclass == "conflict":
            return _use(entry, "owner_default_policy")
        if qclass == "legal_disclosure" and has_answer and policy == "owner_default":
            return _hold("legal_disclosure_needs_owner_approved_row", entry, qclass)
        return _hold("do_not_default_no", entry, qclass)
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
    if policy in {"", "owner_approved", "owner_default"}:
        return _use(entry, "approved_answer")
    return _hold("policy_" + policy, entry)


def heard_about(found_on: str = "careers_site", default: str = "Careers site",
                options: list[str] | None = None) -> str:
    """Answer for "How did you hear about us?" from the real source.

    found_on: careers_site (the employer's own board or ATS, the default),
    linkedin (only when the job was actually found there), board:<name> or
    referral. If a dropdown is given, return the closest option, else the
    plain answer. Never claims a referral that did not happen.
    """
    source = (found_on or "careers_site").strip().lower()
    if source in {"careers_site", "ats", "company_site", "employer"}:
        wanted = [default, "Careers site", "Company website", "Company career site", "Corporate website",
                  "Job board", "Internet", "Search engine / internet", "Other"]
    elif source == "linkedin":
        wanted = ["LinkedIn", "Social media", "Job board", "Other"]
    elif source.startswith("board:"):
        name = source.split(":", 1)[1].strip()
        wanted = [name, "Job board", "Other"]
    elif source == "referral":
        wanted = ["Referral", "Employee referral", "Other"]
    else:
        wanted = [found_on, "Other"]
    if not options:
        return wanted[0]
    lowered = {opt.lower(): opt for opt in options}
    for candidate in wanted:
        if candidate and candidate.lower() in lowered:
            return lowered[candidate.lower()]
    for candidate in wanted:
        for low, opt in lowered.items():
            if candidate and candidate.lower() in low:
                return opt
    return wanted[0]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("bank")
    parser.add_argument("--question", required=True)
    args = parser.parse_args(argv)
    entries = parse_bank(Path(args.bank).read_text(encoding="utf-8"))
    result = resolve(args.question, entries)
    extra = f" handoff_kind={result['handoff_kind']}" if result.get("handoff_kind") else ""
    print(f"action={result['action']} reason={result['reason']} type={result.get('type')}{extra}")
    return 0 if result["action"] == "use" else 2


if __name__ == "__main__":
    raise SystemExit(main())
