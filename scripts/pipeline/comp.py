#!/usr/bin/env python3
"""Compensation and location policy. Public research cannot fill a form.

  python scripts/pipeline/comp.py gate policy.yaml --market city-a --field base
  python scripts/pipeline/comp.py add-source policy.yaml --market city-a \\
      --title "Posting range" --url https://example.com/jobs/1 --retrieved 2026-12-01 \\
      --note "Range printed on the posting" --suggested-base 100000 --out policy.yaml

`expected` changes only when the owner edits it and sets approved: true.
add-source appends a citation and, if given, a suggested amount under `proposal`.
It never copies that amount into `expected` and never sets approved to true.
"""
from __future__ import annotations

import argparse
import copy

from pcommon import dump_yaml, load_yaml

FIELDS = ("base", "bonus_annual", "equity_annual")


def find_market(policy: dict, market_id: str):
    for market in policy.get("markets") or []:
        if market.get("id") == market_id:
            return market
    return None


def form_value(policy: dict, market_id: str, field: str) -> dict:
    """Whether an amount may be typed into an application form."""
    if field not in FIELDS:
        return {"use": False, "reason": "unknown_field", "value": None, "field": field}
    market = find_market(policy or {}, market_id)
    if market is None:
        return {"use": False, "reason": "unknown_market", "value": None, "field": field, "market": market_id}
    if not market.get("approved"):
        return {
            "use": False,
            "reason": "not_approved",
            "value": None,
            "field": field,
            "market": market_id,
            "currency": market.get("currency"),
        }
    expected = market.get("expected") or {}
    amount = expected.get(field)
    if amount is None or amount == "":
        return {
            "use": False,
            "reason": "no_approved_amount",
            "value": None,
            "field": field,
            "market": market_id,
            "currency": market.get("currency"),
        }
    return {
        "use": True,
        "reason": "owner_approved",
        "value": amount,
        "field": field,
        "market": market_id,
        "currency": market.get("currency"),
    }


def location_answer(policy: dict, market_id: str) -> dict:
    market = find_market(policy or {}, market_id)
    if market is None:
        return {"use": False, "reason": "unknown_market", "value": None, "market": market_id}
    if not market.get("approved"):
        return {"use": False, "reason": "not_approved", "value": None, "market": market_id}
    model = market.get("work_model")
    if not model:
        return {"use": False, "reason": "no_work_model", "value": None, "market": market_id}
    return {"use": True, "reason": "owner_approved", "value": model, "market": market_id}


def add_source(policy: dict, market_id: str, source: dict) -> dict:
    """Return a new policy with a citation appended. Does not approve anything."""
    updated = copy.deepcopy(policy or {"markets": []})
    market = find_market(updated, market_id)
    if market is None:
        raise KeyError(f"unknown market {market_id}")
    title = (source.get("title") or "").strip()
    url = (source.get("url") or "").strip()
    if not title or not (url.startswith("https://") or url.startswith("http://")):
        raise ValueError("a source needs a title and an http(s) url")
    citation = {
        "title": title,
        "url": url,
        "retrieved": source.get("retrieved") or "",
        "note": source.get("note") or "",
    }
    market.setdefault("sources", []).append(citation)
    # A suggested number is stored beside the policy and clears approval.
    # A citation with no number leaves approved and expected untouched.
    if source.get("suggested_base") is not None:
        proposal = market.setdefault("proposal", {})
        proposal["suggested_base"] = source["suggested_base"]
        proposal["currency"] = market.get("currency")
        proposal["from"] = title
        proposal["approved"] = False
        market["approved"] = False
    return updated


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)

    gate = sub.add_parser("gate")
    gate.add_argument("policy")
    gate.add_argument("--market", required=True)
    gate.add_argument("--field", default="base")

    loc = sub.add_parser("location")
    loc.add_argument("policy")
    loc.add_argument("--market", required=True)

    add = sub.add_parser("add-source")
    add.add_argument("policy")
    add.add_argument("--market", required=True)
    add.add_argument("--title", required=True)
    add.add_argument("--url", required=True)
    add.add_argument("--retrieved", default="")
    add.add_argument("--note", default="")
    add.add_argument("--suggested-base", type=int, default=None)
    add.add_argument("--out", required=True)

    args = parser.parse_args(argv)
    policy = load_yaml(args.policy)
    if args.cmd == "gate":
        result = form_value(policy, args.market, args.field)
        print(f"use={result['use']} reason={result['reason']} value={result['value']}")
        return 0 if result["use"] else 2
    if args.cmd == "location":
        result = location_answer(policy, args.market)
        print(f"use={result['use']} reason={result['reason']} value={result['value']}")
        return 0 if result["use"] else 2
    updated = add_source(policy, args.market, {
        "title": args.title,
        "url": args.url,
        "retrieved": args.retrieved,
        "note": args.note,
        "suggested_base": args.suggested_base,
    })
    dump_yaml(args.out, updated)
    market = find_market(updated, args.market)
    print(f"sources={len(market.get('sources') or [])} approved={market.get('approved')} -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
