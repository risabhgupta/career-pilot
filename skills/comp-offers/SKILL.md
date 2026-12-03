---
name: comp-offers
description: >-
  Record public compensation research as citations, gate expected salary and
  work-model answers on owner approval, and compare offer letters using only
  the numbers on those letters. Use when a form asks for pay or location
  policy, when the owner pastes salary research, or when an offer arrives.
  Never invents a figure or sends a negotiation note.
license: MIT
metadata:
  version: "1.0"
  bot: career-pilot
---

# Compensation policy and offers

Pay typed into a form comes from `local/comp_policy.yaml`
(copy `bots/career-pilot/config_examples/comp_policy.example.yaml`).
Offer terms the owner copied from a letter live in `local/offers.yaml`
(copy `bots/career-pilot/config_examples/offers.example.yaml`).

## Research is not an answer

Public pages are citations. Useful public sources, used as the owner or a
web search actually retrieved them, include a company's level split of base,
stock and bonus, the range printed on the posting, and public wage filings.
Do not type a number from any of those into `expected` yourself.

```bash
python scripts/pipeline/comp.py add-source local/comp_policy.yaml \
  --market city-a --title "Posting" --url https://example.com/jobs/1 \
  --retrieved YYYY-MM-DD --note "what the page showed" \
  --suggested-base 100000 --out local/comp_policy.yaml
```

`--suggested-base` is stored under `proposal` and clears `approved`.
Leave it off when the page has no figure you can point at.
The owner copies a number into `expected` and sets `approved: true`.

Before a form gets a base, bonus or equity figure:

```bash
python scripts/pipeline/comp.py gate local/comp_policy.yaml --market city-a --field base
```

Use the amount only when the script prints `use=True`. Otherwise hold the
application. Do not pick the nearest dropdown band. Location and work model
use `comp.py location` the same way. Sponsorship yes/no stays in the answer
bank; this skill does not invent it.

## Offers

Compare only fields present on the offer records. A missing bonus or equity
grant is missing, not zero. Different currencies are not added and not ranked
against each other.

```bash
python scripts/pipeline/offers.py local/offers.yaml \
  --policy local/comp_policy.yaml --out local/offers/compare.json
```

`--include-counter` puts the approved expected base into the draft only when
`gate` would allow that base and the currency matches. Otherwise the counter
stays `[owner to fill]`.

The draft does not accept or decline. The owner sends it, if they send
anything. Negotiation points may say the offer base is below the approved
expected, or that visa sponsorship is not stated yes when the policy lists
it as a must-have. They may not introduce a third number.
