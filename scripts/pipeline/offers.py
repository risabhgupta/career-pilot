#!/usr/bin/env python3
"""Compare offers using only the fields on the offer records and an approved policy.

  python scripts/pipeline/offers.py offers.yaml --policy comp_policy.yaml --out compare.json

Missing bonus or equity stays missing. It is not treated as zero. Offers in
different currencies are not added together and are not ranked against each
other. The negotiation draft does not accept, decline, or name a counter
unless --include-counter is set and that amount is an approved expected base
in the same currency.
"""
from __future__ import annotations

import argparse

from pcommon import load_yaml, write_json
from comp import find_market, form_value

COMPONENTS = ("base", "bonus_annual", "equity_annual")


def _components(offer: dict) -> dict:
    missing = [key for key in COMPONENTS if offer.get(key) is None or offer.get(key) == ""]
    present = {key: offer[key] for key in COMPONENTS if key not in missing}
    cash = None
    total = None
    notes = []
    if "base" in present and "bonus_annual" in present:
        cash = present["base"] + present["bonus_annual"]
    elif "base" in present:
        notes.append("cash omitted because bonus_annual is missing; missing is not zero")
    if cash is not None and "equity_annual" in present:
        total = cash + present["equity_annual"]
    elif cash is not None:
        notes.append("total omitted because equity_annual is missing; missing is not zero")
    return {
        "id": offer.get("id"),
        "company": offer.get("company"),
        "role": offer.get("role"),
        "currency": offer.get("currency"),
        "base": present.get("base"),
        "bonus_annual": present.get("bonus_annual"),
        "equity_annual": present.get("equity_annual"),
        "cash": cash,
        "total": total,
        "missing": missing,
        "notes": notes,
        "location": offer.get("location"),
        "work_model": offer.get("work_model"),
        "visa_sponsorship": offer.get("visa_sponsorship") or "unknown",
        "start_date": offer.get("start_date"),
        "pto_days": offer.get("pto_days"),
        "source": offer.get("source"),
    }


def _market_for(policy: dict | None, offer: dict):
    if not policy:
        return None
    if offer.get("market"):
        return find_market(policy, offer["market"])
    currency = offer.get("currency")
    matches = [m for m in policy.get("markets") or [] if m.get("currency") == currency]
    return matches[0] if len(matches) == 1 else None


def _points(offer: dict, policy: dict | None) -> list[dict]:
    points = []
    market = _market_for(policy, offer)
    if market is None:
        points.append({"field": "base", "note": "no single approved market for this currency; counter stays [owner to fill]"})
    else:
        gate = form_value(policy, market["id"], "base")
        if gate["use"] and offer.get("base") is not None and offer.get("currency") == gate.get("currency"):
            if offer["base"] < gate["value"]:
                points.append({
                    "field": "base",
                    "offer": offer["base"],
                    "approved_expected": gate["value"],
                    "currency": offer["currency"],
                })
        elif not gate["use"]:
            points.append({"field": "base", "note": "expected base is not approved; counter stays [owner to fill]"})
    musts = ((policy or {}).get("rules") or {}).get("must_haves") or []
    if "visa_sponsorship" in musts and offer.get("visa_sponsorship") != "stated_yes":
        points.append({
            "field": "visa_sponsorship",
            "note": "visa sponsorship is not stated yes on this offer",
            "value": offer.get("visa_sponsorship") or "unknown",
        })
    for key in COMPONENTS:
        if offer.get(key) is None or offer.get(key) == "":
            points.append({"field": key, "note": "missing on the offer record"})
    # de-duplicate missing-component notes that _components already surfaces
    seen = set()
    unique = []
    for point in points:
        marker = (point.get("field"), point.get("note"), point.get("offer"))
        if marker in seen:
            continue
        seen.add(marker)
        unique.append(point)
    return unique


def _draft(offer: dict, policy: dict | None, include_counter: bool) -> dict:
    lines = [
        "Hello,",
        "",
        f"Thank you for the offer for the {offer.get('role') or '[role]'} role at {offer.get('company') or '[company]'}.",
        "I would like to review the full package before I reply.",
        "This draft does not accept or decline.",
    ]
    counter = "[owner to fill]"
    market = _market_for(policy, offer)
    if include_counter and market is not None:
        gate = form_value(policy, market["id"], "base")
        if gate["use"] and gate.get("currency") == offer.get("currency"):
            counter = f"{gate['value']} {gate['currency']} base (approved expected)"
            lines.append(f"The approved expected base on file is {counter}.")
    if counter == "[owner to fill]":
        lines.append("Counter: [owner to fill]. No figure is invented here.")
    lines += ["", "[owner name]", "", "[draft only — do not send until the owner approves this exact text]"]
    return {"send": False, "text": "\n".join(lines), "counter": counter}


def compare(offers: list[dict], policy: dict | None = None, include_counter: bool = False) -> dict:
    rows = [_components(offer) for offer in offers]
    currencies = {row["currency"] for row in rows if row.get("currency")}
    same = len(currencies) == 1 and len(rows) > 0
    complete = same and all(row["total"] is not None for row in rows)
    base_only = same and not complete and all(row["base"] is not None for row in rows)
    ranking = None
    if complete:
        ranking = [row["id"] for row in sorted(rows, key=lambda row: row["total"], reverse=True)]
    elif base_only:
        ranking = [row["id"] for row in sorted(rows, key=lambda row: row["base"], reverse=True)]
    focus = rows[0] if len(rows) == 1 else None
    negotiation = None
    if focus is not None:
        negotiation = {
            "offer_id": focus["id"],
            "points": _points(offers[0], policy),
            "draft": _draft(offers[0], policy, include_counter),
        }
    elif rows:
        negotiation = {
            "offer_id": None,
            "points": [],
            "draft": None,
            "note": "More than one offer. Pick one before drafting a reply.",
        }
    return {
        "offers": rows,
        "same_currency": same,
        "ranking": ranking,
        "ranking_basis": "total" if complete else "base" if base_only else None,
        "negotiation": negotiation,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("offers")
    parser.add_argument("--policy")
    parser.add_argument("--out", required=True)
    parser.add_argument("--include-counter", action="store_true")
    args = parser.parse_args(argv)
    payload = load_yaml(args.offers)
    offers = payload["offers"] if isinstance(payload, dict) else payload
    policy = load_yaml(args.policy) if args.policy else None
    result = compare(offers, policy, args.include_counter)
    write_json(args.out, result)
    print(f"offers={len(result['offers'])} basis={result['ranking_basis']} -> {args.out}")


if __name__ == "__main__":
    main()
