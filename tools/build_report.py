"""Build docs/TachyonPulse_Viva_Report.docx from docs/VIVA_REPORT.md.

Usage:  python tools/build_report.py
Needs:  pip install python-docx

Understands only the small Markdown subset the report uses:
# / ## / ### headings, "- " bullets, "1. " numbered items, "> " answer boxes,
| tables |, ``` code blocks ```, **bold** and `code` inside a line.
"""

import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Inches

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "VIVA_REPORT.md"
OUT = ROOT / "docs" / "TachyonPulse_Viva_Report.docx"

BLUE = RGBColor(0x1F, 0x4E, 0x79)
INLINE = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`)")


def shade(element_pr, fill):
    """Give a paragraph or table cell a background colour."""
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    element_pr.append(shd)


def left_border(paragraph, color="2E75B6"):
    """Draw a thick coloured line on the left of a paragraph (used for answer boxes)."""
    borders = OxmlElement("w:pBdr")
    left = OxmlElement("w:left")
    for key, val in (("val", "single"), ("sz", "24"), ("space", "8"), ("color", color)):
        left.set(qn(f"w:{key}"), val)
    borders.append(left)
    paragraph._p.get_or_add_pPr().append(borders)


def add_inline(paragraph, text, bold=False):
    """Add text, turning **bold** and `code` into formatted runs."""
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**"):
            for k, piece in enumerate(part[2:-2].split("`")):  # odd pieces were inside `code`
                run = paragraph.add_run(piece)
                run.bold = True
                if k % 2:
                    run.font.name = "Consolas"
        elif part.startswith("`"):
            run = paragraph.add_run(part[1:-1])
            run.font.name = "Consolas"
            run.font.color.rgb = RGBColor(0xC0, 0x39, 0x2B)
        else:
            paragraph.add_run(part).bold = bold


def add_table(doc, rows):
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    cells = [r for r in cells if not all(set(c) <= set("-: ") for c in r)]  # drop |---| line
    table = doc.add_table(rows=len(cells), cols=len(cells[0]))
    table.style = "Table Grid"
    for i, row in enumerate(cells):
        for j, value in enumerate(row):
            cell = table.cell(i, j)
            add_inline(cell.paragraphs[0], value, bold=(i == 0))
            if i == 0:
                shade(cell._tc.get_or_add_tcPr(), "D9E2F3")
    doc.add_paragraph()


def set_styles(doc):
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(6)
    for name, size in (("Title", 26), ("Heading 1", 18), ("Heading 2", 14), ("Heading 3", 12)):
        style = doc.styles[name]
        style.font.name = "Calibri"
        style.font.size = Pt(size)
        style.font.color.rgb = BLUE
        style.font.bold = True
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.space_before = Pt(14 if name != "Title" else 0)
        style.paragraph_format.space_after = Pt(6)
    for section in doc.sections:
        section.left_margin = section.right_margin = Inches(1)
        section.top_margin = section.bottom_margin = Inches(1)


def build(md_text):
    doc = Document()
    set_styles(doc)
    lines = md_text.splitlines()
    i, first_h1 = 0, True
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                p = doc.add_paragraph()
                p.paragraph_format.space_after = Pt(0)
                shade(p._p.get_or_add_pPr(), "F2F2F2")
                run = p.add_run(lines[i] or " ")
                run.font.name, run.font.size = "Consolas", Pt(9.5)
                i += 1
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(lines[i])
                i += 1
            add_table(doc, rows)
            continue
        elif line.startswith("# "):
            if first_h1:
                doc.add_paragraph(line[2:], style="Title")
                first_h1 = False
            else:
                doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
                doc.add_heading(line[2:], level=1)
        elif line.startswith("## "):
            doc.add_heading(line[3:], level=2)
        elif line.startswith("### "):
            doc.add_heading(line[4:], level=3)
        elif line.lstrip().startswith("- "):
            level = 2 if line.startswith("  ") else 1
            add_inline(doc.add_paragraph(style="List Bullet" if level == 1 else "List Bullet 2"), line.lstrip()[2:])
        elif re.match(r"\d+\. ", line):
            num, text = line.split(" ", 1)
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.35)
            p.paragraph_format.first_line_indent = Inches(-0.25)
            p.add_run(num + " ").bold = True
            add_inline(p, text)
        elif line.startswith("> "):
            p = doc.add_paragraph()
            shade(p._p.get_or_add_pPr(), "E8F1FB")
            left_border(p)
            add_inline(p, line[2:])
        elif line.strip():
            p = doc.add_paragraph()
            add_inline(p, line)
            if line.startswith("**") and line.endswith("**"):  # viva question: keep with its answer
                p.paragraph_format.keep_with_next = True
                p.paragraph_format.space_after = Pt(2)
        i += 1
    return doc


if __name__ == "__main__":
    build(SRC.read_text(encoding="utf-8")).save(OUT)
    print(f"Wrote {OUT}")
    sys.exit(0)
