#!/usr/bin/env python3
"""Build an ATS-safe, single-column CV (.docx, optional .pdf) from a candidate YAML.

Usage:
  python build_cv.py local/candidate_profile.yaml -o local/cv/cv.docx [--theme band|minimal]
                     [--font Calibri] [--pdf]

Input shape: bots/linkedin-job-manager/templates/candidate_profile.example.yaml
(schema: schemas/candidate_profile.schema.json). `**bold**` inside bullets is honoured.

ATS design choices (see ../references/ats-rules.md):
- one column, no tables or text boxes, contact details in the body (not header/footer)
- standard section names, reverse-chronological, "Mon YYYY – Mon YYYY" dates
- real text bullets (U+2022), standard fonts, hyperlinks with visible URLs
- colour is decoration only (paragraph shading and borders); extraction order equals reading order
"""
import argparse
import datetime as dt
import shutil
import subprocess
import sys
from pathlib import Path

import yaml
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
import docx.opc.constants as C

MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def fmt_date(v):
    if v is None:
        return ""
    s = str(v).strip()
    if s.lower() in ("present", "current", "now"):
        return "Present"
    if isinstance(v, (dt.date, dt.datetime)):
        return f"{MONTHS[v.month - 1]} {v.year}"
    parts = s.split("-")
    if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
        return f"{MONTHS[int(parts[1]) - 1]} {parts[0]}"
    return s


def span(a, b):
    a, b = fmt_date(a), fmt_date(b)
    return f"{a} – {b}" if a and b else (a or b)


class CV:
    def __init__(self, theme, font, primary, accent, page, body=10.5):
        self.theme, self.font = theme, font
        self.NAVY, self.TEAL = primary, accent
        self.TINT, self.INK, self.MUTE, self.SUB = "E9F2F4", "1F2937", "5B6575", "A7E3E8"
        self.doc = Document()
        sec = self.doc.sections[0]
        if page.lower() == "letter":
            sec.page_width, sec.page_height = Inches(8.5), Inches(11)
        else:
            sec.page_width, sec.page_height = Inches(8.27), Inches(11.69)
        self.LM = Inches(0.65)
        sec.left_margin = sec.right_margin = self.LM
        sec.top_margin = Inches(0.0 if theme == "band" else 0.5)
        sec.bottom_margin = Inches(0.5)
        sec.header_distance = sec.footer_distance = Inches(0)
        self.TEXTW = sec.page_width - 2 * self.LM
        st = self.doc.styles["Normal"]
        st.font.name, st.font.size = font, Pt(body)
        st.font.color.rgb = RGBColor.from_string(self.INK)
        rf = st.element.rPr.rFonts
        for a in ("ascii", "hAnsi", "eastAsia", "cs"):
            rf.set(qn("w:" + a), font)
        pf = st.paragraph_format
        pf.space_before = pf.space_after = Pt(0)
        pf.line_spacing = 1.04

    # --- primitives ---------------------------------------------------------
    def run(self, p, text, bold=False, italic=False, size=None, color=None):
        parts = str(text).split("-")
        r = p.add_run(parts[0])
        r.bold, r.italic = bold, italic
        for part in parts[1:]:  # non-breaking hyphen; extracts as ASCII '-'
            r._r.append(OxmlElement("w:noBreakHyphen"))
            t = OxmlElement("w:t")
            t.text = part
            t.set(qn("xml:space"), "preserve")
            r._r.append(t)
        if size:
            r.font.size = Pt(size)
        if color:
            r.font.color.rgb = RGBColor.from_string(color)
        return r

    def para(self, after=0, before=0, align=None):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_after, p.paragraph_format.space_before = Pt(after), Pt(before)
        if align is not None:
            p.alignment = align
        return p

    @staticmethod
    def shade(p, fill):
        sh = OxmlElement("w:shd")
        sh.set(qn("w:val"), "clear")
        sh.set(qn("w:color"), "auto")
        sh.set(qn("w:fill"), fill)
        p._p.get_or_add_pPr().append(sh)

    @staticmethod
    def borders(p, **sides):
        bdr = OxmlElement("w:pBdr")
        for side in ("top", "left", "bottom", "right"):
            if side in sides:
                sz, color, space = sides[side]
                b = OxmlElement("w:" + side)
                for k, v in (("val", "single"), ("sz", sz), ("space", space), ("color", color)):
                    b.set(qn("w:" + k), str(v))
                bdr.append(b)
        p._p.get_or_add_pPr().append(bdr)

    def bleed(self, p):
        p.paragraph_format.left_indent = -self.LM
        p.paragraph_format.right_indent = -self.LM

    @staticmethod
    def link(p, url, text, color, size):
        r_id = p.part.relate_to(url, C.RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
        h = OxmlElement("w:hyperlink")
        h.set(qn("r:id"), r_id)
        r, rPr = OxmlElement("w:r"), OxmlElement("w:rPr")
        c = OxmlElement("w:color")
        c.set(qn("w:val"), color)
        s = OxmlElement("w:sz")
        s.set(qn("w:val"), str(int(size * 2)))
        rPr.append(c)
        rPr.append(s)
        r.append(rPr)
        t = OxmlElement("w:t")
        t.text = text
        t.set(qn("xml:space"), "preserve")
        r.append(t)
        h.append(r)
        p._p.append(h)

    # --- blocks -------------------------------------------------------------
    def header(self, c):
        band = self.theme == "band"
        fg = "FFFFFF" if band else self.MUTE

        def line(after=0):
            if band:
                p = self.para(after, 0, WD_ALIGN_PARAGRAPH.CENTER)
                self.bleed(p)
                self.shade(p, self.NAVY)
            else:
                p = self.para(after, 0, WD_ALIGN_PARAGRAPH.LEFT)
            return p

        if band:
            self.run(line(), " ", size=12)
        self.run(line(), c["name"], bold=True, size=26, color="FFFFFF" if band else self.NAVY)
        if c.get("headline"):
            self.run(line(3 if not band else 0), c["headline"], size=11.5, color=self.SUB if band else self.TEAL)
        if band:
            self.run(line(), " ", size=4)
        loc = " ".join(x for x in [c.get("location", ""), f"({c['relocation']})" if c.get("relocation") else ""] if x)
        if loc:
            self.run(line(), loc, size=9.5, color=fg)
        p = line()
        bits = []
        if c.get("phone"):
            bits.append(("text", c["phone"]))
        if c.get("email"):
            bits.append(("link", "mailto:" + c["email"], c["email"]))
        for lk in c.get("links", []) or []:
            bits.append(("link", lk["url"], lk.get("label") or lk["url"]))
        for i, b in enumerate(bits):
            if i:
                self.run(p, "  |  ", size=9.5, color=fg)
            if b[0] == "text":
                self.run(p, b[1], size=9.5, color=fg)
            else:
                self.link(p, b[1], b[2], fg, 9.5)
        if band:
            self.run(line(), " ", size=9)
            p = self.para()
            self.bleed(p)
            self.shade(p, self.TEAL)
            self.run(p, " ", size=2.5)
        else:
            self.borders(p, bottom=(18, self.NAVY, 6))

    def heading(self, text):
        p = self.para(after=4, before=11)
        p.paragraph_format.keep_with_next = True
        if self.theme == "band":
            self.shade(p, self.TINT)
            self.borders(p, left=(36, self.TEAL, 6))
            p.paragraph_format.left_indent = Pt(6)
        else:
            self.borders(p, bottom=(6, self.TEAL, 2))
        self.run(p, text.upper(), bold=True, size=11.5, color=self.NAVY)

    def rich(self, p, text):
        for i, part in enumerate(str(text).split("**")):
            if part:
                self.run(p, part, bold=(i % 2 == 1), color=(self.NAVY if i % 2 == 1 else None))

    def bullet(self, text=None):
        p = self.doc.add_paragraph(style="List Bullet")
        pf = p.paragraph_format
        pf.left_indent, pf.first_line_indent = Inches(0.22), Inches(-0.16)
        pf.space_after, pf.space_before = Pt(2.2), Pt(0)
        if text:
            self.rich(p, text)
        return p

    def kv(self, label, value):
        w = Inches(1.8)
        p = self.para(after=2.6)
        p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = w, -w
        p.paragraph_format.tab_stops.add_tab_stop(w)
        self.run(p, label + ":", bold=True, color=self.NAVY)
        self.run(p, "\t" + value)

    def dated(self, left_bold, left_rest, dates, before=7):
        p = self.para(before=before)
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.tab_stops.add_tab_stop(self.TEXTW, WD_TAB_ALIGNMENT.RIGHT)
        self.run(p, left_bold, bold=True, size=12, color=self.NAVY)
        if left_rest:
            self.run(p, "  |  " + left_rest, size=10, color=self.MUTE)
        self.run(p, "\t" + dates, bold=True, size=10.5, color=self.TEAL)

    def role(self, r):
        self.dated(r["company"], r.get("location", ""), span(r.get("start"), r.get("end")))
        p = self.para(after=1.5)
        p.paragraph_format.keep_with_next = True
        self.run(p, r["title"], bold=True, size=11)
        if r.get("stack"):
            p = self.para(after=3)
            p.paragraph_format.keep_with_next = True
            self.run(p, "Tech: ", bold=True, size=9, color=self.TEAL)
            self.run(p, r["stack"], italic=True, size=9.5, color=self.MUTE)
        for b in r.get("bullets", []) or []:
            self.bullet(b)

    def finish(self):
        for lvl in self.doc.part.numbering_part.element.iter(qn("w:lvl")):
            fmt, lt = lvl.find(qn("w:numFmt")), lvl.find(qn("w:lvlText"))
            if fmt is not None and fmt.get(qn("w:val")) == "bullet" and lt is not None:
                lt.set(qn("w:val"), "\u2022")
                rPr = lvl.find(qn("w:rPr"))
                if rPr is None:
                    rPr = OxmlElement("w:rPr")
                    lvl.append(rPr)
                rfn = rPr.find(qn("w:rFonts"))
                if rfn is None:
                    rfn = OxmlElement("w:rFonts")
                    rPr.append(rfn)
                for a in ("ascii", "hAnsi", "cs", "eastAsia"):
                    rfn.set(qn("w:" + a), self.font)
                c = OxmlElement("w:color")
                c.set(qn("w:val"), self.TEAL)
                rPr.append(c)


def build(data, out, theme=None, font=None):
    st = data.get("style", {}) or {}
    cv = CV(theme or st.get("theme", "band"), font or st.get("font", "Calibri"),
            st.get("primary", "14284B"), st.get("accent", "0E7C86"), st.get("page_size", "A4"))
    c = data["candidate"]
    cv.doc.core_properties.title = f"{c['name']} - Resume"
    cv.doc.core_properties.author = c["name"]
    cv.doc.core_properties.subject = c.get("headline", "")
    cv.header(c)
    if data.get("summary"):
        cv.heading("Summary")
        cv.rich(cv.para(), " ".join(str(data["summary"]).split()))
    if data.get("skills"):
        cv.heading("Technical Skills")
        for s in data["skills"]:
            cv.kv(s["category"], ", ".join(s["items"]))
    if data.get("experience"):
        cv.heading("Experience")
        for r in data["experience"]:
            cv.role(r)
    if data.get("projects"):
        cv.heading("Projects")
        for pr in data["projects"]:
            p = cv.para(before=4)
            cv.run(p, pr["name"], bold=True, color=cv.NAVY)
            if pr.get("url"):
                cv.run(p, "  |  ")
                cv.link(p, pr["url"], pr["url"], cv.MUTE, 9.5)
            for b in pr.get("bullets", []) or []:
                cv.bullet(b)
    if data.get("education"):
        cv.heading("Education")
        for e in data["education"]:
            cv.dated(e["degree"], "", span(e.get("start"), e.get("end")), before=2)
            p = cv.para()
            cv.run(p, "  |  ".join(x for x in [e.get("institution"), e.get("location")] if x), italic=True, color=cv.MUTE)
            for n in e.get("notes", []) or []:
                cv.bullet(n)
    if data.get("publications"):
        cv.heading("Publications & Technical Writing")
        for pub in data["publications"]:
            p = cv.bullet()
            cv.run(p, pub["title"] + "  |  ")
            cv.link(p, pub["url"], pub["url"], cv.MUTE, 9.5)
    extras = list(data.get("awards", []) or []) + list(data.get("certifications", []) or [])
    if extras:
        cv.heading("Awards & Certifications")
        for a in extras:
            cv.bullet(a)
    cv.finish()
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    cv.doc.save(out)
    return out


def to_pdf(docx_path):
    exe = shutil.which("soffice") or shutil.which("libreoffice")
    if not exe:
        sys.exit("LibreOffice not found; open the .docx in Word and export to PDF instead.")
    subprocess.run([exe, "--headless", "--convert-to", "pdf", "--outdir", str(docx_path.parent), str(docx_path)],
                   check=True, capture_output=True)
    return docx_path.with_suffix(".pdf")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("profile")
    ap.add_argument("-o", "--out", default="local/cv/cv.docx")
    ap.add_argument("--theme", choices=["band", "minimal"])
    ap.add_argument("--font")
    ap.add_argument("--pdf", action="store_true", help="also export PDF with LibreOffice")
    a = ap.parse_args()
    data = yaml.safe_load(Path(a.profile).read_text(encoding="utf-8"))
    out = build(data, a.out, a.theme, a.font)
    print("saved", out)
    if a.pdf:
        print("saved", to_pdf(out))


if __name__ == "__main__":
    main()
