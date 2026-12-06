#!/usr/bin/env python3
"""Application policy: the owner's standing rules for filling forms.

  python scripts/pipeline/policy.py consent local/application_policy.yaml \\
      --kind arbitration --employer "Example Corp"
  python scripts/pipeline/policy.py consent local/application_policy.yaml --kind marketing
  python scripts/pipeline/policy.py consent local/application_policy.yaml --kind privacy --required
  python scripts/pipeline/policy.py limits local/application_policy.yaml --company "Example Corp"

Consent rules:
- optional consents (marketing, talent community, data sharing): untick
- a required privacy notice or terms-of-use box: tick
- binding authorisations (arbitration, NDA, background check, AI screening,
  recording): hold unless the owner approved that kind for that employer
Nothing here approves anything on its own: approvals are rows the owner wrote.
"""
from __future__ import annotations

import argparse

from pcommon import load_yaml, norm_company

BINDING = {"arbitration", "nda", "background_check", "ai_screening", "recording"}


def new_question_policy(policy: dict) -> str:
    value = ((policy or {}).get("new_form_questions") or {}).get("policy", "hold")
    return value if value in {"hold", "infer_and_report"} else "hold"


def consent_decision(policy: dict, kind: str, employer: str = "", required: bool = False) -> dict:
    """tick, untick or hold for one checkbox."""
    kind = (kind or "").strip().lower()
    if kind in BINDING:
        for row in ((policy or {}).get("consents") or {}).get("approved") or []:
            if norm_company(row.get("employer", "")) == norm_company(employer) and kind in (row.get("kinds") or []):
                return {"action": "tick", "reason": "owner_approved_for_employer", "kind": kind}
        return {"action": "hold", "reason": "binding_needs_per_employer_approval", "kind": kind}
    if required:
        return {"action": "tick", "reason": "required_privacy_or_terms", "kind": kind}
    return {"action": "untick", "reason": "optional_consent", "kind": kind}


def limits_for(policy: dict, company: str) -> dict:
    limits = (policy or {}).get("limits") or {}
    excluded = {norm_company(name) for name in limits.get("excluded_companies") or []}
    return {
        "cap": limits.get("per_company_cap", 3),
        "excluded": norm_company(company) in excluded,
        "min_per_round": limits.get("min_per_round", 3),
        "max_per_round": limits.get("max_per_round", 20),
    }


def stored_legal_answer(policy: dict, topic: str) -> str | None:
    for row in ((policy or {}).get("legal_disclosures") or {}).get("stored_answers") or []:
        if row.get("topic") == topic and row.get("answer"):
            return row["answer"]
    return None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    con = sub.add_parser("consent")
    con.add_argument("policy")
    con.add_argument("--kind", required=True)
    con.add_argument("--employer", default="")
    con.add_argument("--required", action="store_true")
    lim = sub.add_parser("limits")
    lim.add_argument("policy")
    lim.add_argument("--company", required=True)
    args = parser.parse_args(argv)
    policy = load_yaml(args.policy)
    if args.cmd == "consent":
        result = consent_decision(policy, args.kind, args.employer, args.required)
        print(f"action={result['action']} reason={result['reason']} kind={result['kind']}")
        return 0 if result["action"] != "hold" else 2
    result = limits_for(policy, args.company)
    print(" ".join(f"{k}={v}" for k, v in result.items()))
    return 3 if result["excluded"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
