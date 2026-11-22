# ATS-safe CV rules

Synthesised from public guidance by ATS vendors and resume-parser documentation
(Workday, Greenhouse, Lever, iCIMS, Taleo; parsers such as Textkernel, Sovren /
Daxtra, Affinda), plus recruiter surveys. Checked 2026-11.

## Layout

- One column, top to bottom. Two-column layouts often extract out of order.
- No tables, text boxes, shapes, WordArt, images, icons, logos, photos, charts
  or skill-rating bars.
- Contact details go in the body, not in the Word header or footer.
- Margins of 0.5-0.75 in. A4 or Letter to match the target market.
- Fonts: Calibri, Arial, Helvetica, Lato, Georgia, Garamond, Cambria.
  Body text 10-11 pt, name 20-26 pt, headings 11-13 pt.
- Bullets must be real text characters (•), not images or custom symbol fonts.
- Colour: one or two accents, used only as text colour, paragraph shading or
  borders. Make sure the text still reads in greyscale.

## Sections (standard names; parsers map these)

Summary · Technical Skills (or Skills) · Experience (or Work Experience) ·
Education · Projects · Publications · Certifications · Awards. Use
reverse-chronological order. Avoid creative headings such as "My Journey".

## Experience entries

- Company | Location, then the date range right-aligned, then the title on
  its own line.
- Dates as `Mon YYYY – Mon YYYY` or `Mon YYYY – Present`. Keep them
  consistent and never use seasons. If the parser treats an en dash badly,
  use "to".
- Optional "Tech:" line listing the stack for that role (it boosts keyword
  matches in context).
- Bullets: verb-first, with a quantified result (%, x, $, time, scale), and no
  pronouns. Use 4-6 bullets for recent roles and 2-3 for older ones.

## Keywords

- Mirror the job description's exact terms ("Spring Boot", not "SB"). Spell
  out each acronym once: "Continuous Integration / Continuous Delivery (CI/CD)".
- Put each keyword in context in experience bullets, not only in the
  skills list. Recruiters search on both.
- Aim for 75%+ coverage of the job description's hard skills. Never claim a
  skill that is not true. Interviews and background checks expose it.

## Files

- Submit a text-based PDF unless the portal asks for DOCX. Keep both.
- No scanned PDFs and no password protection. Name the file `Firstname_Lastname_Resume.pdf`.
- Fill the document properties: title "Name - Resume", author "Name".

## Verify

- Extract the text (`pdftotext cv.pdf -`). Check that the name is on line 1,
  email and phone are found, headings appear in order, dates parse, and
  there are no ligature (ﬁ, ﬂ) or private-use glyphs.
- Upload to a free parser preview (for example, a Workday or Greenhouse
  "autofill from resume" step) and check the parsed fields.
