#!/usr/bin/env python3
"""Read-only discovery through LinkedIn's public, logged-out guest search endpoint.

  python scripts/discovery/linkedin_guest_search.py --queries "senior backend engineer" "staff software engineer" \
      --locations "London, England, United Kingdom" Singapore --window 24h --out local/jobs/roundN/li.json

Safety (see bots/career-pilot/knowledge/guardrails.md): no login, no cookies, no profile views, no
messages, no connection requests. At least 3 s between calls (default 5 s); the run stops on the first
HTTP 429 and records which queries finished, so the next run resumes where this one stopped.
This only finds candidate postings: the application itself goes to the employer's own site.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import time
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import fetch  # noqa: E402

WINDOWS = {"24h": "r86400", "72h": "r259200", "7d": "r604800"}
ENDPOINT = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?"


def parse_cards(markup: str, query: str) -> list[dict]:
    out = []
    for card in markup.split("<li>")[1:]:
        m = re.search(r"jobPosting:(\d+)", card)
        if not m:
            continue

        def g(pattern):
            x = re.search(pattern, card, re.S)
            return html.unescape(x.group(1).strip()) if x else ""

        out.append({"id": m.group(1),
                    "title": g(r'base-search-card__title">(.*?)<'),
                    "company": g(r'base-search-card__subtitle">.*?>\s*(.*?)\s*</a>') or g(r'base-search-card__subtitle">\s*(.*?)\s*<'),
                    "location": g(r'job-search-card__location">(.*?)<'),
                    "posted": g(r'datetime="([^"]+)"'),
                    "query": query,
                    "url": f"https://www.linkedin.com/jobs/view/{m.group(1)}"})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--queries", nargs="+", required=True)
    ap.add_argument("--locations", nargs="+", required=True)
    ap.add_argument("--window", choices=WINDOWS, default="24h")
    ap.add_argument("--experience", default="4", help="f_E filter: 4 = mid-senior, 5 = director; '' for any")
    ap.add_argument("--pages", type=int, default=1, help="pages of 10 cards per query (max 3 recommended)")
    ap.add_argument("--delay", type=float, default=5.0, help="seconds between calls (minimum 3)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    delay = max(a.delay, 3.0)

    out_path = Path(a.out)
    state_path = out_path.with_suffix(".done.json")
    found = {x["id"]: x for x in json.loads(out_path.read_text())} if out_path.exists() else {}
    done = set(json.loads(state_path.read_text())) if state_path.exists() else set()
    stopped = False
    calls = 0
    for loc in a.locations:
        for q in a.queries:
            key = f"{q}|{loc}|{a.window}"
            if key in done:
                continue
            for page in range(a.pages):
                params = {"keywords": q, "location": loc, "f_TPR": WINDOWS[a.window], "start": page * 10}
                if a.experience:
                    params["f_E"] = a.experience
                status, body = fetch(ENDPOINT + urllib.parse.urlencode(params), headers={"Accept": "text/html"})
                calls += 1
                if status == 429:
                    stopped = True
                    break
                if status != 200:
                    print(f"skip {status}: {q} / {loc}", file=sys.stderr)
                    break
                for card in parse_cards(body.decode("utf-8", "replace"), q + "|" + loc):
                    found.setdefault(card["id"], card)
                time.sleep(delay)
            if stopped:
                break
            done.add(key)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(list(found.values()), indent=1))
            state_path.write_text(json.dumps(sorted(done)))
        if stopped:
            break
    print(f"calls={calls} unique_roles={len(found)} {'STOPPED on HTTP 429: resume later' if stopped else 'complete'}")


if __name__ == "__main__":
    main()
