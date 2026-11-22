#!/usr/bin/env python3
"""Check a CV the way an ATS parser sees it, and score keyword coverage against job descriptions.

Usage:
  python ats_check.py cv.pdf [--jd jd1.txt --jd jd2.txt] [--keywords kw.txt]

Checks: text is extractable, name on first line, email/phone found, standard headings present and
in order, date ranges parse, no ligature/private-use glyphs. Keyword coverage: words and phrases
from each JD (or a keyword list) that appear in the CV. Add missing keywords ONLY if they are true.
Requires `pdftotext` (poppler-utils) for PDFs; .docx is read with python-docx.
"""
import argparse
import collections
import re
import subprocess
import sys

HEADINGS = ["SUMMARY", "TECHNICAL SKILLS", "EXPERIENCE", "EDUCATION"]
STOP = set("""a an and or the of to in for with on at by from as is are be will you your our we they this that
these those it its into across using use who what how about than more most can able including within
team teams work working role experience years strong plus etc per new our their such other""".split())


def extract(path):
    if path.lower().endswith(".pdf"):
        return subprocess.run(["pdftotext", path, "-"], capture_output=True, text=True, check=True).stdout
    from docx import Document
    d = Document(path)
    return "\n".join(p.text for p in d.paragraphs)


VOCAB = __import__("pathlib").Path(__file__).resolve().parent.parent / "references" / "tech_keywords.txt"


def jd_terms(text, top=40):
    if VOCAB.exists():
        low = text.lower()
        vocab = [v.strip() for v in VOCAB.read_text().splitlines() if v.strip()]
        found = [v for v in vocab if re.search(r"(?<![a-z0-9])" + re.escape(v) + r"(?![a-z0-9])", low)]
        if found:
            return found
    return _heuristic_terms(text, top)


def _heuristic_terms(text, top=40):
    """Heuristic: technical-looking terms (capitalised words, acronyms, tokens with + # . /) and their pairs.
    Prefer a curated --keywords file for real decisions."""
    toks = re.findall(r"[A-Za-z][A-Za-z0-9+#./-]*", text)
    keep = []
    for i, w in enumerate(toks):
        lw = w.lower().strip(".-/")
        if lw in STOP or len(lw) < 2:
            continue
        sentence_start = i == 0 or text[max(0, text.find(w) - 2):text.find(w)].strip() in (".", "")
        if re.search(r"[+#/]|\.[a-z]", w) or w.isupper() or (w[0].isupper() and not sentence_start):
            keep.append(lw)
    common = set("""we you our the this will join about benefits location apply equal opportunity employer
    company job description requirements responsibilities qualifications preferred status veteran disability
    gender race religion national origin military life people one any not have take means someone select""".split())
    keep = [k for k in keep if k not in common]
    return [t for t, _ in collections.Counter(keep).most_common(top)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cv")
    ap.add_argument("--jd", action="append", default=[])
    ap.add_argument("--keywords")
    a = ap.parse_args()
    t = extract(a.cv)
    lines = [l.strip() for l in t.splitlines() if l.strip()]
    ok = True

    def report(label, good, detail=""):
        nonlocal ok
        ok &= bool(good)
        print(f"[{'PASS' if good else 'FAIL'}] {label} {detail}")

    report("text extractable", len(t) > 500, f"({len(t)} chars)")
    report("name first line", bool(lines) and len(lines[0].split()) <= 5, repr(lines[0] if lines else ""))
    report("email found", re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", t))
    report("phone found", re.search(r"\+?\d[\d ()-]{7,}\d", t))
    up = t.upper()
    pos = [(m.start() if (m := re.search(r"^\s*" + h + r"\s*$", up, re.M)) else -1) for h in HEADINGS]
    report("standard headings in order", all(p >= 0 for p in pos) and pos == sorted(pos), str(dict(zip(HEADINGS, pos))))
    dates = re.findall(r"[A-Z][a-z]{2} \d{4} – (?:Present|[A-Z][a-z]{2} \d{4})", t)
    report("date ranges parse", len(dates) >= 2, f"({len(dates)} found)")
    bad = re.findall(r"[\ufb00-\ufb06\uf000-\uf8ff\ufffd]", t)
    report("no ligature/private-use glyphs", not bad, str(set(bad)) if bad else "")

    low = t.lower()
    sets = []
    if a.keywords:
        sets.append((a.keywords, [k.strip().lower() for k in open(a.keywords) if k.strip()]))
    for j in a.jd:
        sets.append((j, jd_terms(open(j, encoding="utf-8", errors="ignore").read())))
    for name, kws in sets:
        hit = [k for k in kws if re.search(r"(?<![a-z0-9])" + re.escape(k) + r"(?![a-z0-9])", low)]
        miss = [k for k in kws if k not in hit]
        print(f"\n{name}: {len(hit)}/{len(kws)} = {100 * len(hit) // max(1, len(kws))}% keyword coverage")
        print("  missing (add only if TRUE):", ", ".join(miss[:25]))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
