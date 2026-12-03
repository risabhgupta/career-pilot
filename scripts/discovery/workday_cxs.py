#!/usr/bin/env python3
"""Search Workday career sites through the public CXS JSON endpoint (no login).

  python scripts/discovery/workday_cxs.py --tenants local/workday_tenants.json \
      --queries "senior backend" "staff software engineer" --criteria local/search_criteria.yaml --out out.json

workday_tenants.json: [["tenant", "wdN", "SiteName"], ...], taken from a careers URL like
https://<tenant>.<wdN>.myworkdayjobs.com/<SiteName>. Workday only reports "Posted Today / Yesterday /
N Days Ago", so --max-days is applied to that text. Workday rate-limits (HTTP 429) quickly: the sweep
stops a tenant on any non-200 and keeps going with the next.
Applying needs a per-employer Workday account, which this script never touches.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import fetch, load_criteria, location_ok, title_ok  # noqa: E402


def posted_days(text: str):
    t = (text or "").lower()
    if "today" in t:
        return 0
    if "yesterday" in t:
        return 1
    m = re.search(r"(\d+)\+?\s*day", t)
    return int(m.group(1)) if m else None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tenants", required=True)
    ap.add_argument("--queries", nargs="+", required=True)
    ap.add_argument("--criteria")
    ap.add_argument("--max-days", type=int, default=7)
    ap.add_argument("--delay", type=float, default=1.5)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    crit = load_criteria(a.criteria)
    tenants = json.loads(Path(a.tenants).read_text())
    results, seen = [], set()
    for tenant, wd, site in tenants:
        base = f"https://{tenant}.{wd}.myworkdayjobs.com"
        for q in a.queries:
            body = json.dumps({"appliedFacets": {}, "limit": 20, "offset": 0, "searchText": q}).encode()
            status, raw = fetch(f"{base}/wday/cxs/{tenant}/{site}/jobs", data=body,
                                headers={"Content-Type": "application/json"})
            if status != 200:
                print(f"{tenant}: HTTP {status}, moving on", file=sys.stderr)
                break
            for j in json.loads(raw).get("jobPostings", []):
                path = j.get("externalPath")
                days = posted_days(j.get("postedOn", ""))
                if path in seen or days is None or days > a.max_days:
                    continue
                if not title_ok(j.get("title", ""), crit) or not location_ok(j.get("locationsText", ""), crit):
                    continue
                seen.add(path)
                results.append({"source": "workday", "board": tenant, "company": tenant, "title": j["title"],
                                "location": j.get("locationsText", ""), "posted_text": j.get("postedOn"),
                                "id": (j.get("bulletFields") or [path])[0], "url": f"{base}/{site}{path}"})
            time.sleep(a.delay)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps({"matches": results}, indent=1))
    print(f"matches={len(results)} -> {a.out}")


if __name__ == "__main__":
    main()
