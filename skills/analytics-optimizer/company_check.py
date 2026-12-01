#!/usr/bin/env python3
"""Read-only per-company pre-flight check against the owner's tracker.

  python company_check.py "Toast" ["Zeta Global" ...] [--cap 3] [--window-days 0]
  python company_check.py --all            # table of every company, busiest first

Uses tracker_adapter.py (same folder) to read the tracker (default local/tracker.md)
without modifying it. Excluded companies (e.g. the current employer) come from
--exclude or local/excluded_companies.txt (one name per line).

Verdict per company:
  BLOCK  current employer / excluded company, or cap reached (submitted >= cap in window)
  WARN   one below the cap, or a rejection in the last 180 days (similar-role rule), or
         3+ submitted with zero replies after 21+ days (informational only; NOT a blacklist)
  OK     otherwise
--window-days 0 means the whole search (the owner's per-company cap, commonly 2-3).
"""
import argparse
import subprocess
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
def load_excluded(cli, path="local/excluded_companies.txt"):
    names = {n.strip().lower() for n in (cli or []) if n.strip()}
    p = Path(path)
    if p.exists():
        names |= {l.strip().lower() for l in p.read_text().splitlines() if l.strip() and not l.startswith("#")}
    return names


def load(tracker):
    out = subprocess.run([sys.executable, str(HERE / "tracker_adapter.py"), tracker],
                         capture_output=True, text=True, check=True).stdout
    rows = []
    for line in out.splitlines()[2:]:
        c = [x.strip() for x in line.strip("|").split("|")]
        if len(c) >= 7:
            rows.append({"company": c[0], "role": c[1], "applied": date.fromisoformat(c[2]),
                         "status": c[3], "updated": date.fromisoformat(c[6])})
    return rows


def norm(name):
    return " ".join(name.lower().replace(",", " ").split())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("companies", nargs="*")
    ap.add_argument("--tracker", default="local/tracker.md")
    ap.add_argument("--exclude", action="append", default=[], help="company never to apply to (repeatable)")
    ap.add_argument("--cap", type=int, default=3)
    ap.add_argument("--window-days", type=int, default=0)
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()

    EXCLUDED = load_excluded(a.exclude)
    rows = load(a.tracker)
    today = date.today()
    since = today - timedelta(days=a.window_days) if a.window_days else date.min
    by = defaultdict(list)
    for r in rows:
        by[norm(r["company"])].append(r)

    targets = [norm(c) for c in a.companies] or (sorted(by, key=lambda k: -len(by[k])) if a.all else [])
    if not targets:
        ap.error("name at least one company, or use --all")
    print(f"{'company':28} {'in window':>9} {'total':>5} {'replies':>7}  verdict")
    for t in targets:
        apps = [r for k, v in by.items() if k == t or k.startswith(t + " ") for r in v]
        inwin = [r for r in apps if r["applied"] >= since]
        replies = [r for r in apps if r["status"] != "applied"]
        rejected_recent = [r for r in apps if r["status"] == "rejected" and r["updated"] >= today - timedelta(days=180)]
        old_silent = [r for r in apps if r["status"] == "applied" and r["applied"] <= today - timedelta(days=21)]
        why = []
        if t in EXCLUDED:
            verdict, why = "BLOCK", ["excluded company (current employer or owner exclusion)"]
        elif len(inwin) >= a.cap:
            verdict, why = "BLOCK", [f"cap {a.cap} reached"]
        else:
            verdict = "OK"
            if len(inwin) == a.cap - 1:
                verdict, why = "WARN", [f"one below cap {a.cap}"]
            if rejected_recent:
                verdict = "WARN"
                why.append(f"{len(rejected_recent)} rejection(s) in 180 d: skip similar roles")
            if len(old_silent) >= 3 and not replies:
                verdict = "WARN"
                why.append("3+ apps, no reply after 21 d (info only)")
        print(f"{t[:28]:28} {len(inwin):>9} {len(apps):>5} {len(replies):>7}  {verdict} {'; '.join(why)}")


if __name__ == "__main__":
    main()
