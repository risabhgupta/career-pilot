---
name: ats-cv-builder
description: >-
  Use when the owner wants a new, redesigned, tailored or "ATS-friendly" CV
  or resume, asks whether a CV will pass ATS or resume parsers (Workday,
  Greenhouse, Lever, iCIMS, Taleo), or wants keyword coverage against job
  descriptions. Builds a single-column, ATS-safe .docx/.pdf from the
  candidate profile YAML with scripts/build_cv.py and checks it with
  scripts/ats_check.py.
license: MIT
compatibility: Python 3.10+, python-docx, pyyaml; LibreOffice for PDF export; poppler-utils (pdftotext) for checks.
metadata:
  version: "1.0"
  bot: career-pilot
---

# ATS CV builder

## Workflow

1. **Source facts.** Read `local/candidate_profile.yaml`. If it is missing,
   extract it from the owner's latest CV into the shape of
   `bots/career-pilot/templates/candidate_profile.example.yaml`.
   Ask about every ambiguity. Where two documents conflict (CV vs. offer or
   relieving letter), ask the owner and default to the version a background
   check would see.
2. **Write the content** using [references/ats-rules.md](references/ats-rules.md):
   - Summary: 3-5 lines. Title, years, core stack, 1-2 headline results.
   - Skills: grouped rows (Languages, Backend, Data, Cloud, GenAI, ...),
     using the exact names job descriptions use.
   - Bullets: action verb + what + measurable result. Put the number in
     `**bold**`. 4-6 bullets for recent roles, 2-3 for older ones.
   - Never add a skill, metric, title or date that is not in the owner's facts.
3. **Build:**
   `python skills/ats-cv-builder/scripts/build_cv.py local/candidate_profile.yaml -o local/cv/<Name>_Resume.docx --pdf`
   Themes: `band` (navy header band, accent bars) or `minimal` (for
   conservative employers). Fonts: Calibri (default), Arial, Lato, Georgia.
4. **Check:**
   `python skills/ats-cv-builder/scripts/ats_check.py local/cv/<Name>_Resume.pdf --jd jd1.txt --jd jd2.txt`
   Every structural check must PASS. For keyword coverage, aim for 75%+
   against 2-3 real target job descriptions. List the missing keywords and
   ask the owner which ones are true. Add only those.
5. **Review visually.** Render the pages (`pdftoppm -r 70 -png`) and look at
   them. Aim for 1 page under 5 years of experience and 2 full pages
   above that, with no orphan headings and no half-empty last page.
6. Deliver the PDF and the DOCX. Note any fact you changed or need confirmed.

## Gotchas

- Keep contact details in the body. Many parsers drop headers and footers.
- No tables, text boxes, columns, icons, photos or skill bars. Colour is fine
  as paragraph shading and borders, because it does not change extraction order.
- Hyphenated compounds use non-breaking hyphens so lines never split
  "event-driven". They still extract as ASCII "-".
- File name: `Firstname_Lastname_Resume.pdf`. Set the document title and author metadata.
- `optimize_ats.py` and `ats_check.py` scores differ (frequency-weighted vs list
  coverage). Report one consistently and name which.
- Per-JD gap report: `python skills/ats-cv-builder/scripts/optimize_ats.py <resume.pdf> -j jd.txt`.
  Use its missing keywords only as questions for the owner ("do you have X experience?");
  add a term only if true. If it warns "Only N keywords found", the JD file is a 404 or a
  JavaScript shell: fetch the real posting first. Ignore density hints that would mean
  unnatural repetition.
- CV versions: at most 2 variants (for example backend/distributed vs GenAI-backend) that
  only reorder and reword the same true facts. Never add a version-specific skill, metric,
  title or keyword. Record which file went to which application in the tracker
  (`resume: <file name>`) so analytics can compare versions once each has 20+ mature applications.
