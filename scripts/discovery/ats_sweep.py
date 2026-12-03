#!/usr/bin/env python3
"""Sweep public ATS job-board APIs (no browser, no login) and keep roles matching your criteria.

  python scripts/discovery/ats_sweep.py --boards local/jobs/boards.json \
      --criteria local/search_criteria.yaml --out local/jobs/roundN/raw.json [--days 4] [--workers 8]

boards.json maps each ATS to the board slugs to read:
  {"greenhouse": ["slug"], "lever": ["slug"], "ashby": ["slug"], "smartrecruiters": ["Slug"],
   "recruitee": ["slug"], "personio": ["slug"], "workable": ["slug"]}
See bots/career-pilot/config_examples/boards.example.json. Find slugs from a company's careers URL.

Output JSON: {"generated_at", "matches": [...], "live": [[ats, slug, n_jobs]], "errors": [...]}.
Each match has: source, board, company, title, location, posted, url, id, content (trimmed), and
age flags (in_72h / in_7d / in_14d). Postings with no date are kept (posted = null).
Be polite: parallelism is capped at 16 and every request has a timeout.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import html
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import age_flags, company_allowed, fetch, load_criteria, location_ok, parse_iso, title_ok  # noqa: E402


def _json(body: bytes):
    try:
        return json.loads(body.decode("utf-8", "replace"))
    except ValueError:
        return None


def greenhouse(slug):
    st, body = fetch(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true")
    data = _json(body) if st == 200 else None
    for j in (data or {}).get("jobs", []):
        loc = (j.get("location") or {}).get("name", "")
        offices = " ".join(" ".join(filter(None, [o.get("name"), o.get("location")])) for o in j.get("offices") or [])
        yield dict(id=j.get("id"), title=j.get("title", ""), location=(loc + " " + offices).strip(),
                   posted=j.get("first_published") or j.get("updated_at"), url=j.get("absolute_url"),
                   content=html.unescape(j.get("content") or "")[:8000]), (data or {}).get("jobs", [])


def lever(slug):
    st, body = fetch(f"https://api.lever.co/v0/postings/{slug}?mode=json")
    data = _json(body) if st == 200 else None
    if not data:
        st, body = fetch(f"https://api.eu.lever.co/v0/postings/{slug}?mode=json")
        data = _json(body) if st == 200 else None
    for j in data or []:
        cats = j.get("categories") or {}
        locs = " ".join([cats.get("location") or ""] + [str(x) for x in j.get("allLocations") or []])
        yield dict(id=j.get("id"), title=j.get("text", ""), location=locs.strip(), posted=j.get("createdAt"),
                   url=j.get("hostedUrl"), content=(j.get("descriptionPlain") or "")[:8000]), data


def ashby(slug):
    st, body = fetch(f"https://api.ashbyhq.com/posting-api/job-board/{slug}")
    data = _json(body) if st == 200 else None
    jobs = (data or {}).get("jobs", [])
    for j in jobs:
        extra = " ".join((x.get("location") if isinstance(x, dict) else str(x)) for x in j.get("secondaryLocations") or [])
        yield dict(id=j.get("id"), title=j.get("title", ""), location=f"{j.get('location', '')} {extra}".strip(),
                   posted=j.get("publishedAt") or j.get("publishedDate"), url=j.get("jobUrl"),
                   content=(j.get("descriptionPlain") or "")[:8000]), jobs


def smartrecruiters(slug):
    jobs, offset = [], 0
    while offset < 500:  # first 500 postings is plenty for a daily sweep
        st, body = fetch(f"https://api.smartrecruiters.com/v1/companies/{slug}/postings?limit=100&offset={offset}")
        data = _json(body) if st == 200 else None
        page = (data or {}).get("content", [])
        jobs += page
        if len(page) < 100:
            break
        offset += 100
    for j in jobs:
        loc = j.get("location") or {}
        yield dict(id=j.get("id"), title=j.get("name", ""), location=loc.get("fullLocation") or loc.get("city") or "",
                   posted=j.get("releasedDate"), url=f"https://jobs.smartrecruiters.com/{slug}/{j.get('id')}",
                   content=""), jobs


def recruitee(slug):
    st, body = fetch(f"https://{slug}.recruitee.com/api/offers")
    data = _json(body) if st == 200 else None
    jobs = (data or {}).get("offers", [])
    for j in jobs:
        yield dict(id=j.get("id"), title=j.get("title", ""), location=j.get("location") or "",
                   posted=j.get("published_at"), url=j.get("careers_url"),
                   content=html.unescape(re.sub(r"<[^>]+>", " ", j.get("description") or ""))[:8000]), jobs


def personio(slug):
    for dom in ("de", "com"):
        st, body = fetch(f"https://{slug}.jobs.personio.{dom}/xml?language=en", headers={"Accept": "application/xml"})
        if st == 200 and b"<position" in body:
            text = body.decode("utf-8", "replace")
            positions = re.findall(r"<position>(.*?)</position>", text, re.S)
            for p in positions:
                g = lambda tag: html.unescape((re.search(rf"<{tag}>(.*?)</{tag}>", p, re.S) or [None, ""])[1]).strip()
                yield dict(id=g("id"), title=g("name"), location=g("office"), posted=g("createdAt"),
                           url=f"https://{slug}.jobs.personio.{dom}/job/{g('id')}", content=""), positions
            return


def workable(slug):
    st, body = fetch(f"https://apply.workable.com/api/v1/widget/accounts/{slug}?details=false")
    data = _json(body) if st == 200 else None
    jobs = (data or {}).get("jobs", [])
    for j in jobs:
        yield dict(id=j.get("shortcode"), title=j.get("title", ""),
                   location=f"{j.get('city', '')} {j.get('state', '')} {j.get('country', '')}".strip(),
                   posted=j.get("published_on") or j.get("created_at"), url=j.get("url") or j.get("shortlink"),
                   content=""), jobs


ATS = {"greenhouse": greenhouse, "lever": lever, "ashby": ashby, "smartrecruiters": smartrecruiters,
       "recruitee": recruitee, "personio": personio, "workable": workable}


def sweep_board(ats, slug, crit, now, max_age):
    matches, total = [], 0
    try:
        for rec, all_jobs in ATS[ats](slug):
            total = len(all_jobs)
            if not title_ok(rec["title"], crit) or not location_ok(rec["location"] + " " + rec["title"], crit):
                continue
            posted = parse_iso(rec["posted"])
            if posted and posted < now - timedelta(days=max_age):
                continue
            matches.append({"source": ats, "board": slug, "company": slug, **rec,
                            "posted": posted.isoformat() if posted else None, **age_flags(posted, now)})
    except Exception as e:  # one broken board must not stop the sweep
        return ats, slug, matches, total, f"{type(e).__name__}: {e}"
    return ats, slug, matches, total, None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--boards", required=True, help="boards.json (ATS -> slugs)")
    ap.add_argument("--criteria", help="search criteria YAML/JSON (see config_examples)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--days", type=int, help="max posting age in days (default: criteria max_age_days)")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args(argv)

    crit = load_criteria(a.criteria)
    max_age = a.days or crit["max_age_days"]
    boards = json.loads(Path(a.boards).read_text(encoding="utf-8"))
    now = datetime.now(timezone.utc)
    tasks = [(ats, slug) for ats, slugs in boards.items() if ats in ATS for slug in slugs
             if company_allowed(slug, crit)]
    matches, live, errors = [], [], []
    with cf.ThreadPoolExecutor(max_workers=min(a.workers, 16)) as ex:
        futs = [ex.submit(sweep_board, ats, slug, crit, now, max_age) for ats, slug in tasks]
        for f in cf.as_completed(futs):
            ats, slug, found, total, err = f.result()
            if err:
                errors.append([ats, slug, err])
            if total:
                live.append([ats, slug, total])
            matches += found
    matches.sort(key=lambda r: r.get("posted") or "", reverse=True)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps({"generated_at": now.isoformat(), "matches": matches, "live": sorted(live),
                                       "errors": errors[:50]}, indent=1), encoding="utf-8")
    print(f"boards={len(tasks)} live={len(live)} matches={len(matches)} in72h={sum(m['in_72h'] for m in matches)} "
          f"errors={len(errors)} -> {a.out}")


if __name__ == "__main__":
    main()
