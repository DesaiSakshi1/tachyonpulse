"""Build the documents in docs/ from Markdown: viva book, work distribution, test report (Word), product report (PDF).

Usage:  python tools/build_report.py
Needs:  pip install -e .[dev]

The product report has the same design as the reports TachyonPulse makes of a recording (report_design.py).

Understands only the small Markdown subset the reports use:
# / ## / ### headings, "- " bullets, "1. " numbered items, "> " answer boxes,
| tables |, ``` code blocks ```, ![caption](picture), **bold** and `code` inside a line.
In the product report, a table with only one row becomes a row of big numbers.
"""

import math
import re
import sys
from io import BytesIO
from pathlib import Path

from docx import Document
from docx.enum.text import WD_BREAK, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Mm, Pt, RGBColor
from PIL import Image as Picture
from PIL import ImageOps
from reportlab.platypus import Image, KeepTogether, NextPageTemplate, PageBreak, Paragraph, Spacer, Table

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tachyonpulse import report_design as design  # noqa: E402 (the package is found through the line above)

DOCS = ROOT / "docs"


BLUE = RGBColor(0x16, 0x32, 0x4F)
GREY = RGBColor(0x56, 0x63, 0x70)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
DETAIL = re.compile(r"\*\*(.+):\*\* (.+)")  # a line about the document, above the first chapter
SIDES = ("LEFT", "RIGHT", "TOP", "BOTTOM")
PICTURE = re.compile(r"!\[(.+)\]\((.+)\)")
STARTS_BLOCK = re.compile(r"#|\||>|!\[|\s*- |\d+\. ")
QUESTION = re.compile(r"\*\*.+\*\*")  # a viva question: its answer starts a new line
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
            run.font.color.rgb = BLUE
        else:
            paragraph.add_run(part).bold = bold


def add_table(doc, rows):
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    cells = [r for r in cells if not all(set(c) <= set("-: ") for c in r)]  # drop |---| line
    table = doc.add_table(rows=len(cells), cols=len(cells[0]))
    table.style = "Table Grid"
    light_lines(table)
    for i, row in enumerate(cells):
        table.rows[i]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))  # keep a row on one page
        for j, value in enumerate(row):
            cell = table.cell(i, j)
            add_inline(cell.paragraphs[0], value, bold=(i == 0))
            cell.paragraphs[0].paragraph_format.keep_with_next = i < 2  # never leave the heading row alone
            if i == 0:
                shade(cell._tc.get_or_add_tcPr(), "16324F")
                for run in cell.paragraphs[0].runs:
                    run.font.color.rgb = WHITE
    repeat = OxmlElement("w:tblHeader")  # show the heading row again when the table runs over a page
    table.rows[0]._tr.get_or_add_trPr().append(repeat)
    doc.add_paragraph()


def light_lines(table):
    """Thin grey lines between rows only, and a little room above and below the text."""
    borders = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        line = OxmlElement(f"w:{side}")
        line.set(qn("w:val"), "nil" if side in ("left", "right", "insideV") else "single")
        line.set(qn("w:sz"), "4")
        line.set(qn("w:color"), "C9D1D9")
        borders.append(line)
    table._tbl.tblPr.append(borders)
    for row in table.rows:
        for cell in row.cells:
            cell.paragraphs[0].paragraph_format.space_before = Pt(3)
            cell.paragraphs[0].paragraph_format.space_after = Pt(3)


def add_field(paragraph, code):
    """A value that Word works out itself, such as a page number."""
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), code)
    paragraph._p.append(field)


def add_header_and_footer(doc, title):
    section = doc.sections[0]
    section.different_first_page_header_footer = True  # the first page is the cover
    right = section.page_width - section.left_margin - section.right_margin
    header, footer = section.header.paragraphs[0], section.footer.paragraphs[0]
    header.add_run(title)
    footer.add_run("Sakshi Santosh Desai\tPage ")
    footer.paragraph_format.tab_stops.clear_all()
    footer.style.paragraph_format.tab_stops.clear_all()
    footer.paragraph_format.tab_stops.add_tab_stop(right, WD_TAB_ALIGNMENT.RIGHT)
    add_field(footer, "PAGE")
    footer.add_run(" of ")
    add_field(footer, "NUMPAGES")
    for name in ("Header", "Footer"):
        doc.styles[name].font.size, doc.styles[name].font.color.rgb = Pt(9), GREY


def add_picture(doc, caption, path):
    p = doc.add_paragraph()
    p.paragraph_format.keep_with_next = True  # stay on the same page as the caption
    picture = p.add_run().add_picture(str(path), width=Inches(5.8))
    picture._inline.docPr.set("descr", caption)  # alternative text for screen readers
    note = doc.add_paragraph().add_run(caption)
    note.italic, note.font.size = True, Pt(9.5)


def join_wrapped(lines):
    """Put a sentence that was wrapped in the Markdown back on one line, as Markdown viewers do."""
    joined, in_code = [], False
    for line in lines:
        fence = line.startswith("```")
        last = joined[-1] if joined else ""
        new_block = fence or in_code or not line.strip() or STARTS_BLOCK.match(line)
        after_text = last.strip() and not last.startswith(("#", "|", "```", "![")) and not QUESTION.fullmatch(last)
        if new_block or not after_text:
            joined.append(line)
        else:
            joined[-1] = f"{last} {line.strip()}"
        in_code ^= fence
    return joined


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
    for border in doc.styles["Title"].element.findall(f".//{qn('w:pBdr')}"):
        border.getparent().remove(border)
    for section in doc.sections:
        section.page_width, section.page_height = Mm(210), Mm(297)  # A4
        section.left_margin = section.right_margin = Inches(1)
        section.top_margin = section.bottom_margin = Inches(1)


def build_word(md_text):
    doc = Document()
    set_styles(doc)
    lines = join_wrapped(md_text.splitlines())
    add_header_and_footer(doc, lines[0].removeprefix("# "))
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
        elif match := PICTURE.fullmatch(line):
            add_picture(doc, match[1], DOCS / match[2])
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


def markup(text):
    """**bold** and `code` as the tags a PDF paragraph understands."""
    text = design.escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    return re.sub(r"`(.+?)`", rf'<font name="{design.MONO}" size="-0.5">\1</font>', text)


def table_parts(rows):
    cells = [[cell.strip() for cell in row.strip().strip("|").split("|")] for row in rows]
    head, _line, *body = cells
    if len(body) == 1:
        return design.figures(list(zip(head, map(markup, body[0]), strict=True)), strong=True)
    first = 0.27 if len(head) > 2 else 0.4
    shares = (first, *[(1 - first) / (len(head) - 1)] * (len(head) - 1))
    return design.table([[markup(cell) for cell in row] for row in (head, *body)], shares)


def picture_parts(caption, path):
    grey = BytesIO()  # the report is for black and white print, so its pictures are too
    grey_picture = ImageOps.autocontrast(Picture.open(path).convert("L"), cutoff=1)
    grey_picture.point(lambda v: round(255 * (v / 255) ** 0.6)).save(grey, "JPEG", quality=88)
    image = Image(grey)
    scale = min(design.WIDTH / image.imageWidth, 205 / image.imageHeight)
    image.drawWidth, image.drawHeight, image.hAlign = image.imageWidth * scale, image.imageHeight * scale, "LEFT"
    frame = [("BOX", (0, 0), (-1, -1), 0.6, "black"), *((f"{side}PADDING", (0, 0), (-1, -1), 0) for side in SIDES)]
    return [Table([[image]], hAlign="LEFT", style=frame), Paragraph(markup(caption), design.NOTE)]


def build_pdf(md_text, target):
    lines = join_wrapped(md_text.splitlines())
    title = lines[0].removeprefix("# ")
    start = next(n for n, line in enumerate(lines) if line.startswith("## "))
    about = dict(match.groups() for line in lines[:start] if (match := DETAIL.match(line)))
    subtitle, issue = about.pop("Subtitle"), about.pop("Issue")
    levels = []
    for n in range(110):  # a calm line with a stall now and then, as on the cover of a recording's report
        wave = max(0, math.sin(n * 0.17) * math.sin(n * 0.61 + 1)) ** 0.7
        levels.append((wave if wave > 0.35 else 0, n in (59, 60)))
    levels = [(1 if urgent else level * 0.85, urgent) for level, urgent in levels]

    story, lead, i = [NextPageTemplate("page"), PageBreak()], False, start
    story += [design.chapter("")[0], Paragraph("Contents", design.style("Plain", 27, fontName=design.BOLD, leading=33)),
              Spacer(0, 8), design.contents()]  # fmt: skip
    while i < len(lines):
        line = lines[i]
        if line.startswith("## "):
            story += [PageBreak(), *design.chapter(markup(line[3:]))]
            lead = True
        elif line.startswith("### "):
            following = next(text for text in lines[i + 1 :] if text)
            block = [Paragraph(markup(line[4:]), design.H2)]
            picture = next((m for text in lines[i + 1 : i + 5] if (m := PICTURE.fullmatch(text))), None)
            if picture:  # the heading, its text and the picture stay on one page
                block += [Paragraph(markup(following), design.BODY), *picture_parts(picture[1], DOCS / picture[2])]
                i = lines.index(picture[0], i)
            story.append(KeepTogether(block) if picture else block[0])
        elif line.startswith("|"):
            rows = [line]
            while i + 1 < len(lines) and lines[i + 1].startswith("|"):
                i += 1
                rows.append(lines[i])
            story.append(table_parts(rows))
        elif line.startswith("- "):
            story.append(Paragraph(markup(line[2:]), design.BODY, bulletText="\u2022"))
        elif match := re.match(r"(\d+)\. (.+)", line):
            numbered = design.style("Numbered", 10, parent=design.BODY, leftIndent=18, spaceAfter=7)
            story.append(Paragraph(markup(match[2]), numbered, bulletText=f"{match[1]}."))
        elif line.strip():
            story.append(Paragraph(markup(line), design.LEAD if lead else design.BODY))
            lead = False
        i += 1

    design.Document(
        str(target), title, subtitle, f"Product Report  |  {issue}",
        lambda canvas: design.cover(canvas, title.replace(": ", "<br/>"), subtitle, issue, list(about.items()), levels),
    ).multiBuild(story)  # fmt: skip


if __name__ == "__main__":
    words = {
        "VIVA_REPORT.md": "TachyonPulse_Viva_Report.docx",
        "WORK_DISTRIBUTION.md": "TachyonPulse_Work_Distribution.docx",
        "TEST_REPORT.md": "TachyonPulse_Test_Report.docx",
    }
    for source, word in words.items():
        build_word((DOCS / source).read_text(encoding="utf-8")).save(DOCS / word)
    product = DOCS / "TachyonPulse_Product_Report.pdf"
    build_pdf((DOCS / "PRODUCT_REPORT.md").read_text(encoding="utf-8"), product)
    print("Wrote", *words.values(), product.name)
