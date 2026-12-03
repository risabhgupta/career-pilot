#!/usr/bin/env python3
"""Drop roles already seen, and record the new ones.

  python scripts/discovery/dedupe.py --seen local/jobs/seen.jsonl --tracker local/tracker.md \
      --out local/jobs/roundN/new.json raw.json li.json ...

A role is "seen" when its job id or URL appears in seen.jsonl or the tracker, or when its normalised
(company, title, city) key matches. New roles are appended to seen.jsonl with today's date (first-seen
date is what freshness checks should use). Accepts the JSON outputs of the sweep scripts
({"matches": [...]}) or a plain list (the LinkedIn script).
"""
from __future__ import annotations

import argparse
import json
import re
from datetime import date
from pathlib import Path


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def key(r: dict) -> str:
    city = (r.get("location") or "").split(",")[0]
    return f"{norm(r.get('company'))}|{norm(r.get('title'))}|{norm(city)}"


def load_seen(seen_path: Path, tracker: Path | None):
    ids, keys, blob = set(), set(), ""
    if seen_path.exists():
        for line in seen_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            ids.update(str(rec.get(k)) for k in ("id", "url") if rec.get(k))
            if rec.get("key"):
                keys.add(rec["key"])
    if tracker and tracker.exists():
        blob = tracker.read_text(encoding="utf-8")
    return ids, keys, blob


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--seen", required=True)
    ap.add_argument("--tracker")
    ap.add_argument("--out", required=True)
    ap.add_argument("--dry-run", action="store_true", help="do not append to seen.jsonl")
    a = ap.parse_args(argv)

    seen_path = Path(a.seen)
    ids, keys, blob = load_seen(seen_path, Path(a.tracker) if a.tracker else None)
    new, today = [], date.today().isoformat()
    for path in a.inputs:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        for r in (data["matches"] if isinstance(data, dict) else data):
            jid, url, k = str(r.get("id") or ""), r.get("url") or "", key(r)
            if (jid and jid in ids) or (url and url in ids) or k in keys:
                continue
            if jid and re.search(r"(?<![\w-])" + re.escape(jid) + r"(?![\w-])", blob):
                continue
            if url and url in blob:
                continue
            ids.update(x for x in (jid, url) if x)
            keys.add(k)
            new.append({**r, "key": k, "first_seen": today})
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(new, indent=1), encoding="utf-8")
    if not a.dry_run and new:
        seen_path.parent.mkdir(parents=True, exist_ok=True)
        with seen_path.open("a", encoding="utf-8") as fh:
            for r in new:
                fh.write(json.dumps({"id": r.get("id"), "url": r.get("url"), "key": r["key"],
                                     "first_seen": today}) + "\n")
    print(f"new={len(new)} -> {a.out}")


if __name__ == "__main__":
    main()
