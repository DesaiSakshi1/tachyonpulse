"""HTML report: one recording as a single file that opens in any browser, without TachyonPulse or internet."""

from html import escape
from pathlib import PureWindowsPath

from tachyonpulse import blocker, folded, recorder, report, sources

MAX_DEPTH = 100  # shortcut: deeper calls are not drawn; raise it if a report ever cuts off real work

# Black on white like the PDF, so it also prints well: solid bars block the event loop, bold ones are your code.
STYLE = """
:root { color-scheme: light; }
body { max-width: 1000px; margin: 0 auto; padding: 40px 24px; background: #fff; color: #000;
  font: 16px/1.55 "IBM Plex Sans", "Segoe UI", system-ui, sans-serif; print-color-adjust: exact; }
header { border-top: 3px solid; padding-top: 20px; } h1 { margin: 0; font-size: 34px; overflow-wrap: anywhere; }
h2 { margin: 40px 0 10px; font-size: 21px; } p { margin: 6px 0; max-width: 75ch; }
.finding { margin: 20px 0; font-size: 21px; } .caution { border: 1px solid; padding: 12px 16px; }
.scroll { overflow-x: auto; } table { width: 100%; border-collapse: collapse; }
th, td { padding: 8px 10px 8px 0; border-bottom: 1px solid; text-align: left; vertical-align: top; }
.n { text-align: right; white-space: nowrap; } .name { overflow-wrap: anywhere; }
code, pre { font: 13px/1.6 "IBM Plex Mono", Consolas, monospace; }
pre { margin: 10px 0; padding: 10px 14px; overflow-x: auto; border: 1px solid; }
pre b { display: inline-block; min-width: 100%; background: #000; color: #fff; }
.flame { min-width: 640px; } .row { display: flex; }
.bar { height: 22px; margin: 0 2px 2px 0; padding: 0 5px; overflow: hidden; white-space: nowrap; border: 1px solid #000;
  font-size: 13px; line-height: 22px; } .own { font-weight: 600; } .hot { background: #000; color: #fff; }
@media print { tr, pre { break-inside: avoid; } h2 { break-after: avoid; } }
"""


def _flame(node: dict, all_samples: int, kinds: dict[str, str], hot: set[str], depth: int = 0) -> str:
    """Draw a tree node as a bar with its children in a row below it. Widths are shares of the parent."""
    name, value = node["name"], node["value"]
    tone = "hot" if name in hot else "own" if kinds.get(name) == "own" else ""
    children = "".join(
        f'<div style="width:{100 * child["value"] / value:.3f}%">'
        f"{_flame(child, all_samples, kinds, hot, depth + 1)}</div>"
        for child in node["children"]
        if child["value"] / all_samples >= report.MIN_SHARE and depth < MAX_DEPTH
    )
    label = "All working time" if depth == 0 else escape(name.replace("tid:", "Thread "))
    title = f"{label}, {100 * value / all_samples:.1f}%"
    return f'<div class="bar {tone}" title="{title}">{label}</div><div class="row">{children}</div>'


def _source(block: dict) -> str:
    lines = sources.around(block) or [{"line": block["line"], "code": block["code"]}]
    rows = [(line["line"], f"{line['line']:>5}  {escape(line['code'])}") for line in lines]
    return "<pre>" + "\n".join(f"<b>{text}</b>" if n == block["line"] else text for n, text in rows) + "</pre>"


def _blockers(findings: list[dict]) -> str:
    """One table row per blocking line, worst first, with its source code and what to do about it."""
    if not findings:
        return ""
    rows = "".join(
        f'<tr><td class="name"><strong>{escape(f["coroutine"])}()</strong> at '
        f"{escape(PureWindowsPath(f['file']).name)}:{f['line']}{_source(f)}{report.advice_for(f['code'])}</td>"
        f'<td class="n">{f["count"]}</td><td class="n">{f["longest"]:.1f} ms</td>'
        f'<td class="n">{f["total"]:.1f} ms</td></tr>'
        for f in findings
    )
    head = '<th>Line</th><th class="n">Times</th><th class="n">Longest</th><th class="n">In total</th>'
    return f'<h2>Lines that blocked the event loop</h2><div class="scroll"><table><tr>{head}</tr>{rows}</table></div>'


def _finding(profile: dict, stacks: folded.Stacks) -> str:
    blocks = profile["blockers"]
    if profile["mode"] == "async":
        return "Asyncio tasks with their full await chains. Blocking lines are only found in the Threads view."
    if blocks:
        total = sum(b["duration_ms"] for b in blocks)
        times = "once" if len(blocks) == 1 else f"{len(blocks)} times"
        return f"The event loop was blocked {times}, for {total:.0f} ms of {profile['duration']} s in total."
    if folded.loop_busy(stacks) is None:
        return "This app ran no asyncio event loop, so there was nothing to block. See where the time went below."
    if folded.is_idle(stacks):
        return "The app was hardly used, so it cannot be rated. Use it while it records, and record it again."
    return f"Nothing blocked the event loop for more than {blocker.DEFAULT_THRESHOLD_MS} ms."


def build(profile: dict) -> str:
    """Return the whole report. Every name and line of code is escaped: it comes from the profiled program."""
    kinds, all_stacks = profile["kinds"], folded.parse(profile["folded"])
    stacks = report.working_stacks(all_stacks, kinds)
    title = escape(profile["name"] or f"PID {profile['pid']}")
    warning = recorder.busy_warning(profile)
    caution = f'<p class="caution"><strong>Read the times with care.</strong> {warning}</p>' if warning else ""
    work = "<p>The app only waited for work during this recording.</p>"
    if stacks:
        hot = {f"{PureWindowsPath(b['file']).name}:{b['function']}" for b in profile["blockers"]}
        rows = "".join(
            f'<tr><td class="name"><code>{escape(row["function"])}</code></td>'
            f'<td class="n">{row["self_pct"]}%</td></tr>'
            for row in folded.top_functions(stacks)
        )
        work = (
            f'<div class="scroll"><div class="flame">{_flame(folded.to_tree(stacks), stacks.total(), kinds, hot)}</div>'
            "</div><p>A wider bar took more time. Black bars blocked the event loop. Waiting for work is left out. "
            "Point at a bar to read its name and share.</p>"
            f'<h2>Busiest functions</h2><table><tr><th>Function</th><th class="n">Time in it</th></tr>{rows}</table>'
        )
    recorded = escape(profile["created_at"].replace("T", " ").replace("+00:00", " UTC"))
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}, TachyonPulse report</title><style>{STYLE}</style></head><body>
<header><h1>{title}</h1>
<p>PID {profile["pid"]}, {escape(profile["mode"])} view, {profile["duration"]} s, recorded {recorded}</p></header>
<p class="finding">{_finding(profile, all_stacks)}</p>
{caution}
{_blockers(report.group_blocks(profile["blockers"]))}
<h2>Where the time went</h2>
{work}
<p>Confidential: this file contains file names and source code of the application. Made by TachyonPulse, recording
{profile["id"]}.</p>
</body></html>
"""
