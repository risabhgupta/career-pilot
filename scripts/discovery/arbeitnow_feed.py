#!/usr/bin/env python3
"""Read Arbeitnow's free public job-board API (Germany/EU, includes visa-sponsorship tags).

  python scripts/discovery/arbeitnow_feed.py --criteria local/search_criteria.yaml --out out.json [--pages 5]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import fetch, load_criteria, title_ok  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--criteria")
    ap.add_argument("--pages", type=int, default=5)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    crit = load_criteria(a.criteria)
    matches = []
    for page in range(1, a.pages + 1):
        status, body = fetch(f"https://www.arbeitnow.com/api/job-board-api?page={page}")
        if status != 200:
            break
        data = json.loads(body)
        for j in data.get("data", []):
            if not title_ok(j.get("title", ""), crit):
                continue
            created = datetime.fromtimestamp(j["created_at"], tz=timezone.utc).isoformat() if j.get("created_at") else None
            matches.append({"source": "arbeitnow", "board": "arbeitnow", "company": j.get("company_name"),
                            "title": j["title"], "location": j.get("location"), "remote": j.get("remote"),
                            "tags": j.get("tags"), "posted": created, "id": j.get("slug"), "url": j.get("url")})
        if not data.get("links", {}).get("next"):
            break
        time.sleep(1)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps({"matches": matches}, indent=1))
    print(f"matches={len(matches)} -> {a.out}")


if __name__ == "__main__":
    main()
