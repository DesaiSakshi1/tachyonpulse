"""PDF report: what one recording means, for a manager on the first pages and for a developer after that.

Cover, contents, summary, findings with evidence, where the time went, action plan, method. The look is in
report_design.py.
"""

import re
from collections import Counter
from datetime import datetime
from io import BytesIO
from pathlib import PureWindowsPath

from reportlab.lib.colors import black, white
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import Flowable, KeepTogether, NextPageTemplate, PageBreak, Paragraph, Spacer

from tachyonpulse import blocker, folded, recorder, sampler, sources
from tachyonpulse import report_design as design
from tachyonpulse.folded import Stacks
from tachyonpulse.report_design import BODY, BOLD, EMPTY, H2, H3, HAIR, NOTE, SANS, SMALL, SOLID, STRIPED, plain, safe

TITLE = "Application Performance Report"
COVER_BARS = 110
MIN_SHARE = 0.002  # bars under 0.2% of the width cannot be seen, so they are left out
MAX_DEPTH = 40  # shortcut: deeper calls do not fit on one page; split the chart if a report ever needs them

# The same limits as the dashboard (lib.js). 100 ms is what asyncio's debug mode calls a slow callback.
RATINGS = (
    ("High", 100, SOLID, "100 ms or longer", "Users notice it. Fix first."),
    ("Medium", 40, STRIPED, "40 to 100 ms", "Adds up when many requests arrive together. Plan a fix."),
    ("Low", 0, EMPTY, "Under 40 ms", "Small on its own. Fix when the code is changed anyway."),
)
# What to do about a blocking line. The first pattern found in the code wins.
ADVICE = (
    (r"\btime\.sleep\(", "Replace <b>time.sleep()</b> with <b>await asyncio.sleep()</b>. Other requests can then run."),
    (r"\brequests\.|\burlopen\(", "Use an async HTTP client, such as httpx.AsyncClient, and await the call."),
    (r"\bsubprocess\.", "Start the program with <b>await asyncio.create_subprocess_exec()</b>."),
    (r"\.(execute|executemany|fetchone|fetchall|commit)\(", "Use an async database driver, or run the query in a "
     "thread with <b>await asyncio.to_thread()</b>."),
    (r"\bopen\(|\.(read|write)_(text|bytes)\(", "Read or write the file in a thread with "
     "<b>await asyncio.to_thread()</b>."),
)  # fmt: skip
DEFAULT_ADVICE = (
    "Move this work out of the event loop. If it waits for something, use <b>await asyncio.to_thread()</b>. "
    "If it is pure calculation, use a process pool."
)


def _ms(ms: float) -> str:
    return f"{ms / 1000:.2f} s" if ms >= 1000 else f"{ms:.1f} ms"


def _count(number: int, word: str) -> str:
    return f"{number:,} {word}{'' if number == 1 else 's'}"


def _percent(share: float) -> str:
    return "less than 1%" if 0 < share < 1 else f"{share:.0f}%"


def _rating(ms: float) -> tuple:
    return next(rating for rating in RATINGS if ms >= rating[1])


def _priority(ms: float) -> design.Rating:
    return design.Rating(_rating(ms)[0], _rating(ms)[2])


def working_stacks(stacks: Stacks, kinds: dict[str, str]) -> Stacks:
    """Keep what the event loop worked on: no waiting, no other threads (they may only be sleeping) and, when it is
    known whose code is whose, only the user's own code. Without an event loop every thread stays."""
    small: Stacks = Counter()
    loops = {stack[0] for stack in stacks if any(folded.function_name(frame) == folded.LOOP for frame in stack)}
    for stack, count in stacks.items():
        names = [folded.function_name(frame) for frame in stack]
        if (loops and stack[0] not in loops) or any(folded.WAITING.fullmatch(name) for name in names):
            continue
        if "own" in kinds.values():
            stack = tuple(
                f for f, name in zip(stack, names, strict=True) if f.startswith("tid:") or kinds.get(name) == "own"
            )
        small[stack] += count
    return small


def group_blocks(blocks: list[dict]) -> list[dict]:
    """Blocks on the same line are one finding. Worst first."""
    groups: dict[tuple, dict] = {}
    for block in blocks:
        key = (block["coroutine"], block["file"], block["line"])
        group = groups.setdefault(key, {**block, "count": 0, "longest": 0.0, "total": 0.0})
        group["count"] += 1
        group["longest"] = max(group["longest"], block["duration_ms"])
        group["total"] += block["duration_ms"]
    return sorted(groups.values(), key=lambda group: -group["longest"])


def _place(finding: dict) -> str:
    return safe(f"{PureWindowsPath(finding['file']).name}, line {finding['line']}")


def advice_for(code: str) -> str:
    return next((text for pattern, text in ADVICE if re.search(pattern, code)), DEFAULT_ADVICE)


def _levels(blocks: list[dict], seconds: int) -> list[tuple[float, bool]]:
    """The recording as a row of bars for the cover: how long the longest block in each slice was, 0 to 1."""
    longest = [0.0] * COVER_BARS
    for block in blocks:
        first = min(COVER_BARS - 1, max(0, int(COVER_BARS * block["start_ms"] / (1000 * seconds))))
        last = min(COVER_BARS - 1, int(COVER_BARS * (block["start_ms"] + block["duration_ms"]) / (1000 * seconds)))
        for n in range(first, max(first, last) + 1):
            longest[n] = max(longest[n], block["duration_ms"])
    most = max(longest) or 1
    return [(ms / most, 0 < ms == most) for ms in longest]


class CallChart(Flowable):
    """The flame graph: each bar is a function, the bars under it are what it called, and its width is its time."""

    ROW = 17

    def __init__(self, tree: dict, kinds: dict[str, str], hot: set[str]):
        super().__init__()
        self.bars, self.kinds, self.hot, self.cut = [], kinds, hot, False
        self._place(tree, 0.0, 0, tree["value"])
        deepest = max(bar[3] for bar in self.bars)
        self.row = min(self.ROW, 560 / (deepest + 1))  # a deep chart still fits on one page

    def _place(self, node: dict, start: float, depth: int, samples: int):
        self.bars.append((node["name"], start, node["value"] / samples, depth))
        for child in node["children"]:
            if child["value"] / samples >= MIN_SHARE:
                if depth + 1 < MAX_DEPTH:
                    self._place(child, start, depth + 1, samples)
                else:
                    self.cut = True
            start += child["value"] / samples

    def wrap(self, width, _height):
        self.width, self.height = width, self.row * (1 + max(bar[3] for bar in self.bars))
        return self.width, self.height

    def draw(self):
        canvas = self.canv
        for name, start, share, depth in self.bars:
            x, y, width = start * self.width, self.height - self.row * (depth + 1), share * self.width
            hot = name in self.hot
            own = self.kinds.get(name) == "own"
            canvas.setFillColor(black if hot else white)
            canvas.setLineWidth(1 if own else HAIR)
            canvas.rect(x + 0.8, y + 0.8, max(0.4, width - 1.6), self.row - 1.6, fill=1)
            font = BOLD if own or hot else SANS
            label = "All working time" if depth == 0 else plain(name.replace("tid:", "Thread "))
            label = f"{label}  {100 * share:.1f}%"
            if stringWidth(label, font, 8) > width - 9:
                label = design.fit(label.rpartition("  ")[0], font, 8, width - 9)
            if len(label) > 8:
                canvas.setFillColor(white if hot else black)
                canvas.setFont(font, 8)
                canvas.drawString(x + 5, y + self.row / 2 - 2.8, label)


def _contents(facts: list[tuple[str, str]]) -> list:
    return [
        design.chapter("")[0],
        Paragraph("Contents", design.style("Plain", 27, parent=design.H1, fontName=design.BOLD, leading=33,
                                           spaceAfter=8)),
        design.contents(),
        KeepTogether([
            Spacer(0, 26), Paragraph("About this document", H3), design.details(facts),
            Paragraph("Confidential. This document contains file names and source code of the application. Share it "
                      "only with people who may see that code.", SMALL),
        ]),
    ]  # fmt: skip


def _summary(profile: dict, findings: list[dict], busy: float | None) -> list:
    title, seconds = "Executive summary", profile["duration"]
    name = safe(profile["name"] or f"Process {profile['pid']}")
    warning = recorder.busy_warning(profile)
    caution = [design.panel([Paragraph("Read the times with care", H3), Paragraph(warning, BODY)])] if warning else []
    working = "" if busy is None else f" The event loop was working {busy:.0f}% of the time and waiting for the rest."
    if profile["mode"] == "async":
        return design.heading(title, "This recording shows which task was waiting for which.") + [Paragraph(
            "It follows asyncio tasks along their full await chains. This view does not measure blocking lines. Record "
            "the application again in the Threads view to find them.", BODY,
        ), *caution]  # fmt: skip
    if not findings and busy is None:
        return design.heading(title, "This application ran no asyncio event loop, so there was nothing to block.") + [
            Paragraph(
                f"The recording of <b>{name}</b> shows ordinary threads only. The next pages show which functions took "
                "the time.", BODY,
            ),
            *caution,
        ]  # fmt: skip
    if not findings and busy < folded.IDLE_PERCENT:
        return design.heading(title, "The application was hardly used, so it cannot be rated.") + [
            design.figures([("<1%", "of the time working"), (f"{seconds} s", "recorded")], strong=True),
            Paragraph(
                f"The event loop of <b>{name}</b> had almost no work to do. Slow code that did not run cannot be "
                "found. Use the application while it records, and record it again.", BODY,
            ),
            *caution,
        ]  # fmt: skip
    if not findings:
        return design.heading(title, "Nothing blocked the event loop. The application could always answer.") + [
            design.figures([("0", "blocks found"), (f"{seconds} s", "recorded")], strong=True),
            Paragraph(
                f"No line of code held up <b>{name}</b> for longer than the limit. The default limit is "
                f"{blocker.DEFAULT_THRESHOLD_MS} ms.{working} No action is needed for the time that was recorded. "
                "Record again under normal load before you decide that the application has no problem.", BODY,
            ),
            *caution,
        ]  # fmt: skip
    count, total, worst = len(profile["blockers"]), sum(f["total"] for f in findings), findings[0]
    share = min(100, total / seconds / 10)
    most = max(f["total"] for f in findings)
    lines = _count(len(findings), "line")
    rows = [["", "Where", "Time blocked", "Longest", "Priority"]] + [
        [f"{n:02}", f"<b>{safe(f['coroutine'])}()</b><br/>{_place(f)}",
         design.Meter(f["total"] / most, _ms(f["total"]), _rating(f["longest"])[2]), _ms(f["longest"]),
         _priority(f["longest"])]
        for n, f in enumerate(findings, 1)
    ]  # fmt: skip
    times = "once" if count == 1 else f"{count} times"
    return [
        *design.heading(title, f"For {_percent(share)} of the time, nobody could get an answer."),
        design.figures([
            (_percent(share).replace("less than ", "<"), "of the time blocked"),
            (_ms(total), f"lost in {seconds} s"),
            (str(count), "block" if count == 1 else "blocks"),
            (_ms(worst["longest"]), "longest block"),
        ], strong=True),
        design.Squares(share),
        Paragraph("Each square is 1% of the recorded time. In the black part, the application was blocked.", NOTE),
        Paragraph(
            f"TachyonPulse watched <b>{name}</b> for {seconds} seconds. In that time the event loop, the part that "
            f"serves all users in turn, was blocked {times}, for {_ms(total)} of {seconds} s, by {lines} of code."
            f"{working}", BODY,
        ),
        design.side_by_side([
            ("Effect on users", "A request that arrives during a block has to wait until it ends. The longest one here "
                                f"took {_ms(worst['longest'])}."),
            ("Cause", f"Slow work inside code that should never wait. All of it comes from {lines} of code."),
            ("What a fix can win", f"Up to {_ms(total)} in every {seconds} s like these, free to serve other users."),
        ]),
        *caution,
        Paragraph("Findings in order of priority", H2),
        design.table(rows, (0.07, 0.32, 0.31, 0.13, 0.17), (3,)),
        design.panel([
            Paragraph("Where to start", H3),
            Paragraph(f"<b>{safe(worst['coroutine'])}()</b>, {_place(worst)}. {advice_for(worst['code'])}", BODY),
        ]),
    ]  # fmt: skip


def _finding(n: int, finding: dict, seconds: int) -> list:
    count, code = finding["count"], finding["code"]
    lines = sources.around(finding) or [{"line": finding["line"], "code": code or "(source not available)"}]
    while not lines[0]["code"].strip():
        lines = lines[1:]
    while not lines[-1]["code"].strip():
        lines = lines[:-1]
    advice = [Paragraph("Recommendation", H3), Paragraph(advice_for(code), BODY)]
    if ADVICE[0][0] and re.search(ADVICE[0][0], code):
        change = re.sub(ADVICE[0][0], "await asyncio.sleep(", code)
        advice.append(Paragraph(f"<b>{safe(change)}</b>", design.CODE))
    return [KeepTogether([
        Paragraph(f"{n:02}. {safe(finding['coroutine'])}() stops all other work for up to {_ms(finding['longest'])}",
                  H2),
        design.with_rating(f"{safe(finding['file'])}, line {finding['line']}, in {safe(finding['function'])}()",
                         _priority(finding["longest"])),
        design.figures([
            (str(count), "time" if count == 1 else "times"),
            (_ms(finding["longest"]), "longest"),
            (_ms(finding["total"] / count), "average"),
            (_ms(finding["total"]), f"in total, {min(100, finding['total'] / seconds / 10):.1f}% of the recording"),
        ]),
        Paragraph("Evidence", H3),
        design.code_lines([(line["line"], line["code"]) for line in lines], finding["line"]),
        design.panel(advice),
    ])]  # fmt: skip


def _findings(profile: dict, findings: list[dict]) -> list:
    if not findings:
        asynchronous = profile["mode"] == "async"
        return design.heading(
            "Findings", "This view does not measure blocking lines." if asynchronous else "There are no findings."
        )
    blocks, end = profile["blockers"], 1000 * profile["duration"]
    columns = [(max(0, b["start_ms"]), b["duration_ms"], _rating(b["duration_ms"])[2]) for b in blocks]
    limit = RATINGS[0][1]
    line = f" The dashed line is at {limit} ms." if max(c[1] for c in columns) > limit else ""
    caused = "the only block" if len(blocks) == 1 else f"all {len(blocks)} blocks"
    lead = f"{_count(len(findings), 'line')} of code caused {caused}."
    return [
        *design.heading("Findings", lead),
        Paragraph("When the application was blocked", H3),
        design.Columns(columns, end, limit),
        design.Key([(rating[2], rating[3]) for rating in RATINGS]),
        Paragraph(f"Each column is one block, and a taller column is a longer block.{line}", NOTE),
        *[part for n, finding in enumerate(findings, 1) for part in _finding(n, finding, profile["duration"])],
    ]  # fmt: skip


def _work(profile: dict, stacks: Stacks) -> list:
    title = "Where the time was spent"
    if not stacks:
        return design.heading(title, "The application only waited for work during this recording.")
    hot = {f"{PureWindowsPath(b['file']).name}:{b['function']}" for b in profile["blockers"]}
    chart = CallChart(folded.to_tree(stacks), profile["kinds"], hot)
    own = "own" in profile["kinds"].values()
    libraries = " Time in libraries is counted for your function that called them." if own else ""
    cut = f" Calls deeper than {MAX_DEPTH} levels are not drawn." if chart.cut else ""
    busiest = folded.top_functions(stacks)
    top = [row for row in busiest if row["self_pct"] >= 1] or busiest[:1]
    rows = [["Function", "Share of the working time"]] + [
        [safe(row["function"]), design.Meter(row["self_pct"] / (top[0]["self_pct"] or 1), f"{row['self_pct']}%")]
        for row in top
    ]
    lead = f"{safe(top[0]['function'])} took {top[0]['self_pct']}% of the working time."
    return [
        *design.heading(title, lead),
        Paragraph("Read it from top to bottom. A wider bar means more time, and the bars under a function are the "
                  "functions it called. Black bars hold a line that blocked the application. A thick frame "
                  f"is your code, a thin frame is other code. Waiting for work is left out.{libraries}{cut}", BODY),
        chart,
        Paragraph("Busiest functions", H2),
        design.table(rows, (0.5, 0.5)),
    ]  # fmt: skip


def _plan(findings: list[dict]) -> list:
    """What to do, with empty fields to fill in on paper."""
    actions = [
        [f"{n:02}", f"<b>{safe(f['coroutine'])}()</b>, {_place(f)}<br/>{advice_for(f['code'])}", "", ""]
        for n, f in enumerate(findings, 1)
    ] + [["", "Record the application again and compare it with this report.", "", ""]]
    sign = [["Role", "Name", "Signature", "Date"]]
    sign += [[f"{role} by", "", "", ""] for role in ("Prepared", "Reviewed", "Approved")]
    return [
        *design.heading("Action plan", "Give every action an owner and a date."),
        design.table([["", "Action", "Owner", "Due date"], *actions], (0.07, 0.55, 0.2, 0.18)),
        Paragraph("The advice is chosen from the line of code by simple rules. A developer should confirm it.", NOTE),
        KeepTogether([
            Paragraph("Review and approval", H2),
            design.table(sign, (0.19, 0.31, 0.3, 0.2), row_height=36),
        ]),
    ]  # fmt: skip


def _method(profile: dict, samples: int, threads: int) -> list:
    detector = profile["detector"]
    rate = sampler.LIGHT_RATE_HZ if detector == "light" else sampler.SAMPLE_RATE_HZ
    if profile["mode"] == "async":
        method = "Asyncio tasks with their await chains, read from outside the application."
    elif detector == "monitoring":
        method = f"All threads, about {rate} samples a second. Block times measured inside the application."
    else:
        method = f"All threads, about {rate} samples a second, read from outside the application."
    limits = [
        "The report describes only the seconds that were recorded. Slow code that did not run is not in it.",
        "Times come from samples, so a block can be a few milliseconds longer or shorter than shown.",
        "The priority uses the longest block of a line, not how often it ran.",
    ]
    changes = "None. It was not restarted and its code was not edited."
    if detector == "monitoring":
        changes = "A small measuring probe ran inside it during the recording and was then removed. No restart."
        limits[1] = "Block times are exact. Shares of time still come from samples."
    if detector == "light":
        limits.append("Light recordings take fewer samples and can miss blocks shorter than 40 ms.")
    if profile["mode"] == "async":
        limits = limits[:1]
    load = profile["computer_busy"]
    load = "Not measured" if load is None else f"{load:.0f}% busy on average, with all programs together"
    scale = [["Priority", "Longest block", "Meaning"]]
    scale += [[_priority(least), length, meaning] for _name, least, _fill, length, meaning in RATINGS]
    return [
        *design.heading("Method and terms", "Measured on the running application, without stopping it."),
        design.details([
            ("Method", method),
            ("Data", f"{_count(samples, 'sample')} from {_count(threads, 'thread')}"),
            ("Changes to the application", changes),
            ("Load of the computer", load),
        ]),
        KeepTogether([Paragraph("Limits", H2)] + [Paragraph(text, BODY, bulletText="\u2022") for text in limits]),
        KeepTogether([Paragraph("Priority scale", H2), design.table(scale, (0.18, 0.24, 0.58))]),
        KeepTogether([Paragraph("Terms", H2), design.details([
            ("Event loop", "The part of an asyncio application that runs all requests in turn, on one thread."),
            ("Block", "A time in which one piece of code kept the event loop busy, so nothing else could run."),
            ("Sample", "One look at which function every thread is in."),
            ("Coroutine", "A function written with <b>async def</b>. It should give way with <b>await</b> while it "
                          "waits."),
            ("Process ID", "The number the operating system gives a running program."),
        ])]),
    ]  # fmt: skip


def build(profile: dict) -> bytes:
    """Return the whole report as a PDF file."""
    name, number = plain(profile["name"] or f"Process {profile['pid']}"), f"TP-{profile['id']:04}"
    recorded = datetime.fromisoformat(profile["created_at"]).astimezone()
    stacks = folded.parse(profile["folded"])
    findings = group_blocks(profile["blockers"])
    if profile["mode"] == "async":
        result = "Not rated: this view does not measure blocking"
    elif findings:
        result = f"{_count(len(findings), 'finding')}, highest priority: {_rating(findings[0]['longest'])[0]}"
    elif folded.loop_busy(stacks) is None:
        result = "Not rated: no event loop"
    else:
        result = "Not rated: hardly used" if folded.is_idle(stacks) else "No blocking found"
    levels = _levels(profile["blockers"], profile["duration"])
    front = [("Result", result), ("Recorded", f"{recorded:%d %B %Y, %H:%M}"),
             ("Length", _count(profile["duration"], "second"))]  # fmt: skip
    facts = [
        ("Report number", number), ("Application", f"{safe(name)}, process {profile['pid']}"),
        ("Recorded", f"{recorded:%d %B %Y, %H:%M (UTC%:z)}, for {_count(profile['duration'], 'second')}"),
        ("Result", result), ("Prepared with", "TachyonPulse, a profiler for Python 3.15 applications"),
    ]  # fmt: skip

    longest = f"{_ms(findings[0]['longest'])}, the longest block" if findings else ""

    file = BytesIO()
    document = design.Document(
        file, f"{TITLE}: {name}", f"Report {number}", f"{number}  |  Confidential",
        lambda canvas: design.cover(canvas, "Application<br/>Performance Report", name, number, front, levels, longest),
    )  # fmt: skip
    document.multiBuild([
        NextPageTemplate("page"), PageBreak(), *_contents(facts), PageBreak(),
        *_summary(profile, findings, folded.loop_busy(stacks)), PageBreak(),
        *_findings(profile, findings), PageBreak(),
        *_work(profile, working_stacks(stacks, profile["kinds"])), PageBreak(),
        *(_plan(findings) + [PageBreak()] if findings else []),
        *_method(profile, stacks.total(), len({stack[0] for stack in stacks})),
    ])  # fmt: skip
    return file.getvalue()
