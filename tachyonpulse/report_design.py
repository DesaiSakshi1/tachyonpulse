"""The look of the PDF documents: fonts, colours, page frames, charts and tables. What they say is in report.py.

Made for an office printer: only black ink on white A4 paper, no grey areas that print as dots, and a wide left margin
for the holes of a file. Solid, striped and empty shapes do the work of colours.
"""

from collections.abc import Callable
from html import escape
from pathlib import Path

from reportlab.lib.colors import black, white
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import BaseDocTemplate, Flowable, Frame, HRFlowable, PageTemplate, Paragraph, Table
from reportlab.platypus.tableofcontents import TableOfContents

SANS, LIGHT, BOLD, MONO, MONO_BOLD = "PlexSans", "PlexSans-Light", "PlexSans-SemiBold", "PlexMono", "PlexMono-SemiBold"
FILES = {SANS: "sans-regular", LIGHT: "sans-light", BOLD: "sans-semibold", MONO: "mono-regular",
         MONO_BOLD: "mono-semibold"}  # fmt: skip
for _name, _file in FILES.items():
    pdfmetrics.registerFont(TTFont(_name, Path(__file__).parent / "fonts" / f"{_file}.ttf"))
pdfmetrics.registerFontFamily(SANS, normal=SANS, bold=BOLD, italic=SANS, boldItalic=BOLD)
pdfmetrics.registerFontFamily(MONO, normal=MONO, bold=MONO_BOLD, italic=MONO, boldItalic=MONO_BOLD)
KNOWN = set.intersection(*(set(pdfmetrics.getFont(name).face.charToGlyph) for name in FILES))
MAX_TEXT = 300  # one very long name or line of code must not fill a page

SOLID, STRIPED, EMPTY = 3, 2, 1  # how a shape is filled. The worse the rating, the more ink.
HAIR = 0.35  # the thinnest line an office printer still prints clean
PAGE_WIDTH, PAGE_HEIGHT = A4
LEFT, RIGHT = 25 * mm, 18 * mm
WIDTH = PAGE_WIDTH - LEFT - RIGHT


def style(name: str, size: float, **options) -> ParagraphStyle:
    defaults = {"fontName": SANS, "fontSize": size, "leading": size * 1.5, "textColor": black}
    return ParagraphStyle(name, **(defaults | options))


BODY = style("Body", 10, spaceAfter=7)
LEAD = style("Lead", 17, fontName=LIGHT, leading=24, spaceAfter=14)
CELL, SMALL = style("Cell", 9, leading=13), style("Small", 8.5, leading=12.5)
NUMBER = style("Number", 9, leading=13, alignment=TA_RIGHT)
HEAD, NUMBER_HEAD = (style(f"Head{align}", 8.5, fontName=BOLD, leading=12, alignment=align)
                     for align in (0, TA_RIGHT))  # fmt: skip
NOTE = style("Note", 8.5, leading=12.5, spaceBefore=5, spaceAfter=10)
CODE = style("Code", 8.5, fontName=MONO, leading=12.5)
H1 = style("H1", 27, fontName=BOLD, leading=33, spaceAfter=10, keepWithNext=1)
H2 = style("H2", 14, fontName=BOLD, leading=19, spaceBefore=18, spaceAfter=6, keepWithNext=1)
H3 = style("H3", 10.5, fontName=BOLD, leading=15, spaceBefore=8, spaceAfter=3, keepWithNext=1)


def plain(text: str) -> str:
    """Text from an unknown program, cut to a safe length. A character the fonts do not have is written as its code
    (\\u0928) instead of an empty box."""
    text = text if len(text) <= MAX_TEXT else text[:MAX_TEXT] + "..."
    return "".join(c if ord(c) in KNOWN and c.isprintable() or c == "\xa0" else ascii(c)[1:-1] for c in text)


def safe(text: str) -> str:
    """The same, for a paragraph: reportlab reads <tags> there, and the text must never act as one."""
    return escape(plain(text))


def fit(text: str, font: str, size: float, width: float) -> str:
    """Cut a text so that it takes at most this width."""
    if stringWidth(text, font, size) <= width:
        return text
    while text and stringWidth(text + "...", font, size) > width:
        text = text[:-1]
    return text and text + "..."


def draw_logo(
    canvas,
    x: float,
    y: float,
):
    """The pulse line and the name, as in the dashboard."""
    pulse = canvas.beginPath()
    pulse.moveTo(x, y + 4)
    for right, up in ((6, 4), (9, 13), (14, -3), (18, 7), (20, 4), (26, 4)):
        pulse.lineTo(x + right, y + up)
    canvas.setLineWidth(1.8)
    canvas.setLineJoin(1)
    canvas.drawPath(pulse)
    canvas.setFont(BOLD, 13)
    canvas.drawString(x + 33, y, "TachyonPulse")


class Document(BaseDocTemplate):
    """A4 pages with a small footer. The cover is drawn by the function the report hands over."""

    def __init__(self, target, title: str, subject: str, footer: str, draw_cover: Callable):
        super().__init__(
            target, pagesize=A4, title=title, author="TachyonPulse", subject=subject, lang="en",
            leftMargin=LEFT, rightMargin=RIGHT, topMargin=24 * mm, bottomMargin=24 * mm,
        )  # fmt: skip
        self.footer, self.total = footer, 0
        frame = Frame(LEFT, self.bottomMargin, WIDTH, self.height, 0, 0, 0, 0)
        self.addPageTemplates([
            PageTemplate("cover", [frame], onPage=lambda canvas, _doc: draw_cover(canvas)),
            PageTemplate("page", [frame], onPage=self._furniture),
        ])  # fmt: skip

    def _furniture(self, canvas, _doc):
        self.total = max(self.total, self.page)  # the contents list needs two passes; the last one knows the total
        canvas.saveState()
        draw_logo(canvas, LEFT, 12 * mm)
        canvas.setFont(SANS, 8)
        canvas.drawString(LEFT + 134, 12 * mm, fit(self.footer, SANS, 8, WIDTH - 200))
        canvas.drawRightString(PAGE_WIDTH - RIGHT, 12 * mm, f"Page {self.page} of {self.total}")
        canvas.restoreState()

    def afterFlowable(self, flowable):  # noqa: N802 (reportlab calls it by this name)
        if isinstance(flowable, Paragraph) and flowable.style.name in ("H1", "H2"):
            level, text = int(flowable.style.name == "H2"), flowable.getPlainText()
            key = f"h{self.seq.nextf('heading')}"
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(text, key, level)
            self.notify("TOCEntry", (level, escape(text), self.page, key))


def fill_shape(canvas, x: float, y: float, width: float, height: float, fill: int):
    """A rectangle that is solid black, striped or empty. Stripes stay sharp in print and in a photocopy."""
    canvas.saveState()
    canvas.setLineWidth(0.6)
    canvas.setFillColor(black if fill == SOLID else white)
    canvas.rect(x, y, width, height, stroke=0, fill=1)
    if fill == STRIPED:
        canvas.saveState()
        edge = canvas.beginPath()
        edge.rect(x, y, width, height)
        canvas.clipPath(edge, stroke=0, fill=0)
        canvas.setLineWidth(0.8)
        for n in range(int((width + height) / 2.6) + 2):
            canvas.line(x + n * 2.6 - height, y, x + n * 2.6, y + height)
        canvas.restoreState()
    canvas.rect(x, y, width, height, stroke=1, fill=0)
    canvas.restoreState()


def cover(canvas, title: str, name: str, corner: str, facts: list[tuple[str, str]], levels: list[tuple[float, bool]],
          note: str = ""):  # fmt: skip
    """Title, a picture made of the levels (height 0 to 1, the longest or not) like an engraving, and the facts."""
    draw_logo(canvas, LEFT, PAGE_HEIGHT - 58)
    canvas.setFont(SANS, 10)
    canvas.drawRightString(PAGE_WIDTH - RIGHT, PAGE_HEIGHT - 58, corner)
    canvas.setLineWidth(3)
    canvas.line(LEFT, PAGE_HEIGHT - 80, PAGE_WIDTH - RIGHT, PAGE_HEIGHT - 80)
    big = Paragraph(title, style("CoverTitle", 46, fontName=BOLD, leading=51))
    _, height = big.wrap(WIDTH, 300)
    big.drawOn(canvas, LEFT, PAGE_HEIGHT - 112 - height)
    canvas.setFont(LIGHT, 21)
    canvas.drawString(LEFT, PAGE_HEIGHT - 112 - height - 36, fit(name, LIGHT, 21, WIDTH))

    bottom, band = 178, 320
    step, middle = WIDTH / len(levels), bottom + band / 2
    longest = next((n for n, (_, urgent) in enumerate(levels) if urgent), None)
    for n, (level, urgent) in enumerate(levels):
        x, half = LEFT + (n + 0.5) * step, 1 + level * (band / 2 - 22)
        canvas.setLineWidth(step * (1 if urgent else 0.66))
        canvas.setDash([] if urgent else [1, 2])  # thin strokes, one above the other, look grey but print sharp
        canvas.line(x, middle - half, x, middle + half)
    canvas.setDash([])
    if note and longest is not None:
        x, top = LEFT + (longest + 0.5) * step, bottom + band
        right = x + stringWidth(note, BOLD, 11) + 20 < PAGE_WIDTH - RIGHT
        canvas.setLineWidth(0.8)
        canvas.lines([(x, top - 20, x, top), (x, top, x + (12 if right else -12), top)])
        canvas.setFont(BOLD, 11)
        (canvas.drawString if right else canvas.drawRightString)(x + (17 if right else -17), top - 4, note)

    label, value = style("FactName", 8.5, leading=13), style("Fact", 11, fontName=BOLD, leading=15)
    table = Table([[[Paragraph(a, label), Paragraph(b, value)] for a, b in facts]], [WIDTH / len(facts)] * len(facts),
        style=[("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 12),
               ("LINEABOVE", (0, 0), (-1, 0), 1.2, black), ("TOPPADDING", (0, 0), (-1, -1), 10),
               ("VALIGN", (0, 0), (-1, -1), "TOP")])  # fmt: skip
    _, height = table.wrap(WIDTH, 200)
    table.drawOn(canvas, LEFT, bottom - 24 - height)


def contents() -> TableOfContents:
    toc = TableOfContents(dotsMinLevel=9)
    toc.levelStyles = [
        style("Toc1", 13, fontName=BOLD, spaceBefore=12, leading=20),
        style("Toc2", 10, leading=16),
    ]
    return toc


class Rating(Flowable):
    """A priority as three boxes and a word: three black boxes are the worst. It needs no colour."""

    def __init__(self, text: str, level: int):
        super().__init__()
        self.text, self.level = text, level

    def wrap(self, _width, _height):
        self.width, self.height = 32 + stringWidth(self.text, BOLD, 9), 13
        return self.width, self.height

    def draw(self):
        for n in range(3):
            fill_shape(self.canv, n * 9 + 0.5, 2.5, 7, 7, SOLID if n < self.level else EMPTY)
        self.canv.setFont(BOLD, 9)
        self.canv.drawString(32, 3, self.text)


class Meter(Flowable):
    """One horizontal bar with its value behind it. Share is 0 to 1 of the longest bar in the column."""

    def __init__(self, share: float, value: str, fill: int = SOLID):
        super().__init__()
        self.share, self.value, self.fill = share, value, fill

    def wrap(self, width, _height):
        self.width, self.height = width, 13
        return width, self.height

    def draw(self):
        length = max(2, (self.width - 52) * self.share)
        fill_shape(self.canv, 0.3, 2, length, 9, self.fill)
        self.canv.setFont(BOLD, 9)
        self.canv.drawString(length + 6, 3.2, self.value)


class Squares(Flowable):
    """100 squares for 100% of the time. The black ones are the part to talk about."""

    def __init__(self, percent: float):
        super().__init__()
        self.black = min(100, max(1, round(percent))) if percent else 0

    def wrap(self, width, _height):
        self.width, self.height = width, 2 * width / 50 + 8
        return width, self.height

    def draw(self):
        step = self.width / 50
        for n in range(100):  # column by column, so that the black part grows from the left
            fill = SOLID if n < self.black else EMPTY
            fill_shape(self.canv, n // 2 * step + 0.3, (1 - n % 2) * step + 4, step - 2.4, step - 2.4, fill)


class Key(Flowable):
    """What the three fills mean, in one line under a chart."""

    def __init__(self, items: list[tuple[int, str]]):
        super().__init__()
        self.items = items

    def wrap(self, width, _height):
        return width, 18

    def draw(self):
        x = 40
        self.canv.setFont(SANS, 8.5)
        for fill, text in self.items:
            fill_shape(self.canv, x, 4, 14, 8, fill)
            self.canv.drawString(x + 19, 5, text)
            x += 19 + stringWidth(text, SANS, 8.5) + 20


class Columns(Flowable):
    """A column chart over time: one column per block, as tall and as wide as the block was long."""

    def __init__(self, columns: list[tuple[float, float, int]], end_ms: float, limit_ms: float):
        super().__init__()
        self.columns, self.end, self.limit = columns, end_ms, limit_ms

    def wrap(self, width, _height):
        self.width, self.height = width, 178
        return width, self.height

    def draw(self):
        canvas, left, bottom, top = self.canv, 40, 30, 170
        width, most = self.width - left, max(length for _, length, _ in self.columns)
        step = next(size for size in (10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10**9) if most / size <= 5)
        scale = (top - bottom) / (step * -(-most // step))
        canvas.setFont(SANS, 8)
        for n in range(int(-(-most // step)) + 1):
            y = bottom + n * step * scale
            canvas.setLineWidth(0.6 if n else 1)
            canvas.setDash([0.6, 2] if n else [])
            canvas.line(left, y, self.width, y)
            canvas.drawRightString(left - 7, y - 2.8, f"{n * step} ms")
        canvas.setDash([])
        for n in range(6):
            canvas.drawCentredString(left + (width - 12) * n / 5, bottom - 13, f"{self.end * n / 5000:g} s")
        canvas.drawCentredString(left + width / 2, 3, "Time since the recording started")
        for start, length, fill in self.columns:
            x = left + (width - 12) * min(1, start / self.end)
            fill_shape(canvas, x, bottom, max(1.2, (width - 12) * length / self.end - 0.8), length * scale, fill)
        if most > self.limit:
            canvas.setLineWidth(1)
            canvas.setDash(3, 2)
            canvas.line(left, bottom + self.limit * scale, self.width, bottom + self.limit * scale)


def chapter(text: str) -> list:
    """A chapter starts with a strong line across the page."""
    return [HRFlowable("100%", 3, color=black, lineCap="butt", spaceBefore=0, spaceAfter=12), Paragraph(text, H1)]


def heading(text: str, lead: str) -> list:
    """The start of a chapter: its name, then the main message in one sentence."""
    return [*chapter(text), Paragraph(lead, LEAD)]


def table(rows: list[list], shares: tuple[float, ...], numbers: tuple[int, ...] = (), row_height: float | None = None):
    """Text or flowables in rows with thin lines. The heading row is repeated on every page it runs over."""
    head, *body = rows
    cells = [[Paragraph(text, NUMBER_HEAD if n in numbers else HEAD) for n, text in enumerate(head)]]
    cells += [
        [Paragraph(cell, NUMBER if n in numbers else CELL) if isinstance(cell, str) else cell
         for n, cell in enumerate(row)] for row in body
    ]  # fmt: skip
    return Table(cells, [WIDTH * share for share in shares], [None] + [row_height] * len(body), repeatRows=1,
        spaceBefore=4, spaceAfter=10, style=[
        ("LINEBELOW", (0, 0), (-1, 0), 1.2, black), ("LINEBELOW", (0, 1), (-1, -1), HAIR, black),
        ("VALIGN", (0, 0), (-1, 0), "BOTTOM"), ("VALIGN", (0, 1), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ])  # fmt: skip


def details(rows: list[tuple[str, str]]) -> Table:
    """Names on the left, values on the right."""
    cells = [[Paragraph(name, style("Name", 9, leading=13)), Paragraph(value, CELL)]
             for name, value in rows]  # fmt: skip
    return Table(cells, [WIDTH * 0.27, WIDTH * 0.73], spaceAfter=8, style=[
        ("LINEBELOW", (0, 0), (-1, -1), HAIR, black), ("LINEABOVE", (0, 0), (-1, 0), HAIR, black),
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ])  # fmt: skip


def figures(items: list[tuple[str, str]], strong: bool = False) -> Table:
    """A row of numbers with what they mean. The strong one is the first thing a reader sees."""
    size, pad = (32, 12) if strong else (19, 0)
    size *= min(1, *((WIDTH / len(items) - pad - 8) / stringWidth(value, BOLD, size) for value, _ in items))
    number, label = (style("Figure", size, fontName=BOLD, leading=size * 1.25),
                     style("Label", 9, leading=12.5))  # fmt: skip
    cells = [
        [
            [Paragraph(value.replace(" ", "\xa0").replace("<", "&lt;"), number), Paragraph(text, label)]
            for value, text in items
        ]
    ]
    return Table(cells, [WIDTH / len(items)] * len(items), spaceBefore=4, spaceAfter=14, style=[
        *([("LINEBEFORE", (1, 0), (-1, -1), HAIR, black), ("LEFTPADDING", (0, 0), (0, -1), 0)] if strong else []),
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0 if not strong else 1, 0), (-1, -1), pad),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ])  # fmt: skip


def side_by_side(parts: list[tuple[str, str]]) -> Table:
    """Short texts next to each other, each under its own small heading."""
    cells = [[[Paragraph(name, H3), Paragraph(text, CELL)] for name, text in parts]]
    return Table(cells, [WIDTH / len(parts)] * len(parts), spaceBefore=6, spaceAfter=8, style=[
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 18), ("TOPPADDING", (0, 0), (-1, -1), 0),
    ])  # fmt: skip


def with_rating(text: str, rating: Rating) -> Table:
    """A line of text with a priority at its right end."""
    return Table([[Paragraph(text, SMALL), rating]], [WIDTH - 76, 76], spaceAfter=4, style=[
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("ALIGN", (1, 0), (1, 0), "RIGHT"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ])  # fmt: skip


def panel(content: list) -> Table:
    """Content in a frame: what the reader should take along."""
    return Table([[content]], [WIDTH], spaceBefore=4, spaceAfter=10, style=[
        ("BOX", (0, 0), (-1, -1), 1.2, black),
        ("LEFTPADDING", (0, 0), (-1, -1), 14), ("RIGHTPADDING", (0, 0), (-1, -1), 14),
        ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
    ])  # fmt: skip


def code_lines(lines: list[tuple[int, str]], marked: int) -> Table:
    """Source code with line numbers. The marked line is white on black."""
    number = style("LineNo", 8.5, fontName=MONO, leading=12.5, alignment=TA_RIGHT)
    number_hit = style(
        "LineNoHit", 8.5, parent=number, textColor=white, alignment=TA_RIGHT, fontName=MONO, leading=12.5
    )
    code_hit = style("CodeHit", 8.5, fontName=MONO, leading=12.5, textColor=white)
    cells, hit = [], 0
    for n, (line, text) in enumerate(lines):
        code = safe(text.expandtabs(4)).replace(" ", "\xa0")
        if line == marked:
            hit = n
            cells.append([Paragraph(f"<b>{line}</b>", number_hit), Paragraph(f"<b>{code}</b>", code_hit)])
        else:
            cells.append([Paragraph(str(line), number), Paragraph(code, CODE)])
    return Table(cells, [40, WIDTH - 40], spaceBefore=2, spaceAfter=8, style=[
        ("BOX", (0, 0), (-1, -1), HAIR, black), ("BACKGROUND", (0, hit), (-1, hit), black),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ])  # fmt: skip
