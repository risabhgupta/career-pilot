#!/usr/bin/env python3
"""Read-only adapter: turn a tracker into the strict table that
scripts/analytics_engine.py expects:

  | Company | Role | Applied | Status | Source | Resume | Updated |

It never edits the source tracker. Output goes to --out (default: stdout).

Two input formats, auto-detected (override with --format):
- table:    the strict example tracker (bots/career-pilot/templates/tracker.example.md):
            a markdown table with Date | Company | Role | ... | Source | ... | Status columns.
- freeform: a running log with dated section headings and bullet/table rows (heuristics below).

Freeform heuristics (best effort, reported at the end):
- a row/bullet counts as an application only if it says it was submitted /
  received / confirmed and is not "not submitted", "skipped", "blocked", etc.
- applied date = explicit date in the line ("20 Nov", "2026-11-21"), else the
  date in the section heading
- source = the ATS hinted by the id (gh -> greenhouse, SR -> smartrecruiters,
  Workday/R-/JR -> workday, Ashby, Lever, iCIMS, Avature, Rippling, TurboHire)
- resume = which CV was live on that date (--resume-versions JSON file, default "default")
- status overrides: lines with "Rejected" / "assessment" / "interview" that
  name an application id update that application's status
"""
import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

YEAR = date.today().year   # override with --year for logs that omit it
MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
# (first day live, version id). Load from --resume-versions, a JSON list like
# [["2026-01-01", "cv-v1"], ["2026-02-10", "cv-v2"]]. Default: one version.
RESUME_VERSIONS = [(date.min, "default")]

YES = re.compile(r"submitted|application received|confirmed|in process|under (?:consideration|review)|"
                 r"in consideration|application submitted|in progress - assessment", re.I)
NO = re.compile(r"not submitted|unsubmitted|not attempted|skipped|to do|blocked|needs owner|"
                r"to apply from own device|owner to apply|apply by hand|closed|form filled|on review page|"
                r"pending|could apply", re.I)
ROLE_START = re.compile(r"\b(?:\(Senior\)|Senior|Sr\.?|Staff|Lead|Principal|SWE|SDE|Software|Engineer|"
                        r"Engineering|Backend|LMTS|PMTS|Advisor|Architect|Java|Systems|AI\b|Forward|"
                        r"Associate|Specialist|Fullstack|Developer|Platform|Principal)", re.I)
ID_RX = re.compile(r"\b(?:gh(?: eu)? \d{6,}|SR \d{9,}|J?R-?\d{6,}|JR\d{6,}|R\d{7,}|JREQ\d+|REF\d+W|"
                   r"PT-JR\d+|FIPL-\d+|\d{8,})\b")


def parse_date(text, fallback):
    m = re.search(r"\b(20\d\d)-(\d\d)-(\d\d)\b", text)
    if m:
        return date(int(m[1]), int(m[2]), int(m[3]))
    m = re.search(r"\b(\d{1,2}) (Nov|Dec|Oct)\b", text, re.I)
    if m:
        return date(YEAR, MONTHS[m[2].lower()], int(m[1]))
    return fallback


def source_of(text):
    t = text.lower()
    for key, name in [("ashby", "ashby"), ("lever", "lever"), ("icims", "icims"), ("avature", "avature"),
                      ("rippling", "rippling"), ("turbohire", "turbohire"), ("workday", "workday"),
                      ("(gh ", "greenhouse"), ("gh ", "greenhouse"), ("(sr ", "smartrecruiters")]:
        if key in t:
            return name
    if re.search(r"\b(?:J?R-?\d{5,}|JR\d+|R\d{7,}|JREQ|REF\d+W|PT-JR)", text):
        return "workday"
    return "company-site"


def resume_for(d):
    v = RESUME_VERSIONS[0][1]
    for start, name in RESUME_VERSIONS:
        if d >= start:
            v = name
    return v


def split_company_role(name):
    name = re.sub(r"^\d+\.\s*", "", name).strip(" -:")
    name = re.sub(r"\(\s*(Senior|Sr\.?)\s*\)", r"\1", name)
    m = ROLE_START.search(name)
    if m and m.start() > 0:
        return name[:m.start()].strip(" -,"), name[m.start():].strip()
    parts = name.split(" ", 1)
    return parts[0], (parts[1] if len(parts) > 1 else "")


def is_strict_header(line):
    cells = [c.strip().lower() for c in line.strip().strip("|").split("|")]
    return line.strip().startswith("|") and "company" in cells and "role" in cells and "status" in cells


STATUS_MAP = [(r"reject|declin|not selected|closed|no longer", "rejected"),
              (r"interview|screen|call", "interview"),
              (r"assessment|oa\b|codesignal|hackerrank", "screened"),
              (r"needs owner|backlog|withdrawn|action needed|not submitted", None)]


def convert_table(lines):
    """Strict example tracker -> analytics table. Rows that are not submitted applications are dropped."""
    header, rows = None, []
    for line in lines:
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if is_strict_header(line):
            header = [c.lower() for c in cells]
            continue
        if header is None or re.match(r"^:?-{2,}", cells[0]):
            continue
        row = dict(zip(header, cells))
        status = row.get("status", "")
        mapped, keep = "applied", True
        for rx, val in STATUS_MAP:
            if re.search(rx, status, re.I):
                mapped, keep = val, val is not None
                break
        if not keep:
            continue
        try:
            applied = date.fromisoformat(row.get("date", "")[:10])
        except ValueError:
            continue
        src = row.get("source", "") or "company-site"
        rows.append(f"| {row.get('company', '')} | {row.get('role', '').replace('|', '/')} | {applied} | {mapped} | "
                    f"{source_of(src) if source_of(src) != 'company-site' else src} | {resume_for(applied)} | {applied} |")
    head = ["| Company | Role | Applied | Status | Source | Resume | Updated |", "|---|---|---|---|---|---|---|"]
    return "\n".join(head + rows) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tracker", nargs="?", default="local/tracker.md")
    ap.add_argument("--out", help="write the converted table here (default stdout)")
    ap.add_argument("--format", choices=["auto", "table", "freeform"], default="auto")
    ap.add_argument("--year", type=int, help="year for dates written without one (default: this year)")
    ap.add_argument("--resume-versions", help="JSON file: [[\"YYYY-MM-DD\", \"version-id\"], ...]")
    a = ap.parse_args()
    global YEAR, RESUME_VERSIONS
    if a.year:
        YEAR = a.year
    if a.resume_versions:
        RESUME_VERSIONS = [(date.fromisoformat(d), v) for d, v in json.loads(Path(a.resume_versions).read_text())]
        RESUME_VERSIONS.sort()
    lines = Path(a.tracker).read_text(encoding="utf-8").splitlines()
    fmt = a.format
    if fmt == "auto":
        fmt = "table" if any(is_strict_header(l) for l in lines) else "freeform"
    if fmt == "table":
        out = convert_table(lines)
        if a.out:
            Path(a.out).write_text(out, encoding="utf-8")
        else:
            sys.stdout.write(out)
        print(f"tracker_adapter: {max(out.count(chr(10)) - 2, 0)} applications (table format)", file=sys.stderr)
        return

    section_date = None
    apps, seen, overrides, skipped = [], {}, [], 0
    for line in lines:
        s = line.strip()
        if s.startswith("#"):
            section_date = parse_date(s, section_date)
            continue
        if not s.startswith("|"):
            # one status per clause: "X assessment due ...; Amazon 1 and 2 Rejected."
            for clause in re.split(r";|\.\s", s):
                if re.search(r"rejected|assessment|interview", clause, re.I) and ID_RX.search(clause):
                    overrides.append(clause)
        text = None
        if s.startswith("|") and not re.match(r"^\|\s*:?-{2,}", s):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if cells and cells[0].lower() in ("role", "company"):
                continue
            if len(cells) >= 3 and not ID_RX.search(cells[0]) and not YES.search(cells[1]):
                name, status = f"{cells[0]} {cells[1]}", " ".join(cells[2:])
            else:
                name, status = cells[0], " ".join(cells[1:])
            text = (name, status)
        elif s.startswith("- ") and re.search(r"\bsubmitted\b", s, re.I):
            body = re.sub(r"^- (?:\d{1,2}:\d\d [A-Z]{2,4}:?|20\d\d-\d\d-\d\d [\d:]+ ?(?:AM|PM)? [A-Z]{2,4}:)\s*", "- ", s)[2:]
            m = re.split(r"\s+-\s+SUBMITTED|:\s*SUBMITTED|,? submitted", body, maxsplit=1, flags=re.I)
            text = (m[0], s)
        if not text:
            continue
        name, status = text
        if not YES.search(status) or NO.search(status.split(".")[0]):
            skipped += 1
            continue
        d = parse_date(status, None) or parse_date(name, None) or section_date
        if not d:
            skipped += 1
            continue
        ids = ID_RX.findall(name + " " + status)
        multi = re.search(r"(\d+) roles \(([\d, ]+)\)", name)
        company, role = split_company_role(name)
        entries = ([(company, f"role {i}", [i]) for i in multi[2].replace(" ", "").split(",")]
                   if multi else [(company, role, ids[:1])])
        for comp, rl, idl in entries:
            soft = f"{comp.lower()}|{re.sub(r'[^a-z0-9]', '', re.sub(r'[(].*', '', rl.lower()))}"
            key = idl[0] if idl else soft
            if key in seen or (not multi and soft in seen):
                continue
            seen[soft] = True
            rec = {"company": comp, "role": rl, "applied": d, "status": "applied",
                   "source": source_of(name + " " + status), "resume": resume_for(d), "updated": d, "ids": idl}
            seen[key] = rec
            apps.append(rec)

    for o in overrides:
        st = ("rejected" if re.search(r"rejected", o, re.I) else
              "interview" if re.search(r"interview", o, re.I) else "screened")
        for rec in apps:
            for i in rec["ids"]:
                if re.search(rf"\b{re.escape(i.split()[-1])}\b[^.;]*?(?:rejected|assessment|interview)", o, re.I) \
                        or re.search(rf"(?:rejected|assessment|interview)[^.;]*?\b{re.escape(i.split()[-1])}\b", o, re.I):
                    rec["status"] = st
                    # "due 1 Dec" is a deadline, not the response date: only trust ISO dates
                    m = re.search(r"\b(20\d\d)-(\d\d)-(\d\d)\b", o)
                    rec["updated"] = date(int(m[1]), int(m[2]), int(m[3])) if m else date.today()

    rows = ["| Company | Role | Applied | Status | Source | Resume | Updated |",
            "|---|---|---|---|---|---|---|"]
    for r in apps:
        rows.append(f"| {r['company']} | {r['role'].replace('|', '/')} | {r['applied']} | {r['status']} | "
                    f"{r['source']} | {r['resume']} | {r['updated']} |")
    out = "\n".join(rows) + "\n"
    if a.out:
        Path(a.out).write_text(out, encoding="utf-8")
    else:
        sys.stdout.write(out)
    print(f"tracker_adapter: {len(apps)} applications, {skipped} non-application rows skipped, "
          f"{sum(r['status'] != 'applied' for r in apps)} status overrides applied", file=sys.stderr)


if __name__ == "__main__":
    main()
