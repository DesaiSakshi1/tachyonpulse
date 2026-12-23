"""HTML report: one recording as a single file that opens in any browser, without TachyonPulse or internet."""

import re
from collections import Counter
from html import escape
from pathlib import PureWindowsPath

from tachyonpulse import blocker, folded, sources
from tachyonpulse.folded import Stacks

MIN_SHARE = 0.002  # bars under 0.2% of the width cannot be seen, so they are left out
MAX_DEPTH = 100  # shortcut: deeper calls are not drawn; raise it if a report ever cuts off real work
# Functions in which an event loop only waits for work. The dashboard uses the same rule (profile.js).
WAITING = re.compile(r"windows_events\.py:IocpProactor\.(_poll|select)|selectors\.py:\w+\.select")
LOOP = "base_events.py:BaseEventLoop.run_forever"

STYLE = """
:root { color-scheme: dark; --bg: #050d18; --box: #0a1728; --line: #1b3a55; --text: #e4f5fc; --soft: #93b4c6;
  --own: #1c7f9d; --other: #3c5669; --hot: #b33a24; }
@media print { :root { color-scheme: light; --bg: #fff; --box: #fff; --line: #b9c4cc; --text: #111; --soft: #444;
  --own: #a9dcec; --other: #d5dde2; --hot: #ffb3a3; } }
body { max-width: 1100px; margin: 0 auto; padding: 32px 20px; background: var(--bg); color: var(--text);
  font: 15px/1.55 system-ui, sans-serif; print-color-adjust: exact; }
h1 { margin: 0; } h2 { margin: 36px 0 10px; font-size: 18px; } p { margin: 6px 0; } .soft { color: var(--soft); }
.finding { margin-top: 18px; font-size: 18px; }
table { width: 100%; border-collapse: collapse; } th { text-align: left; font-weight: 500; color: var(--soft); }
th, td { padding: 7px 10px; border-bottom: 1px solid var(--line); vertical-align: top; overflow-wrap: anywhere; }
.n { text-align: right; white-space: nowrap; } code, pre, .bar { font-family: Consolas, monospace; font-size: 13px; }
pre { margin: 8px 0 0; padding: 8px 12px; overflow-x: auto; background: var(--box); } pre b { color: #ff8a70; }
@media print { pre b { color: #a32210; } }
.scroll { overflow-x: auto; } .flame { min-width: 640px; } .row { display: flex; }
.bar { height: 22px; margin: 0 1px 1px 0; padding: 0 5px; overflow: hidden; white-space: nowrap; line-height: 22px;
  border-radius: 2px; background: var(--other); }
.own { background: var(--own); } .hot { background: var(--hot); }
"""


def _working_stacks(stacks: Stacks, kinds: dict[str, str]) -> Stacks:
    """Keep what the event loop worked on: no waiting, no other threads (they may only be sleeping) and, when it is
    known whose code is whose, only the user's own code. Without an event loop every thread stays."""
    small: Stacks = Counter()
    loops = {stack[0] for stack in stacks if any(folded.function_name(frame) == LOOP for frame in stack)}
    for stack, count in stacks.items():
        names = [folded.function_name(frame) for frame in stack]
        if (loops and stack[0] not in loops) or any(WAITING.fullmatch(name) for name in names):
            continue
        if "own" in kinds.values():
            stack = tuple(
                f for f, name in zip(stack, names, strict=True) if f.startswith("tid:") or kinds.get(name) == "own"
            )
        small[stack] += count
    return small


def _flame(node: dict, all_samples: int, kinds: dict[str, str], hot: set[str], depth: int = 0) -> str:
    """Draw a tree node as a bar with its children in a row below it. Widths are shares of the parent."""
    name, value = node["name"], node["value"]
    share = 100 * value / all_samples
    tone = "hot" if name in hot else "own" if kinds.get(name) == "own" else ""
    children = "".join(
        f'<div style="width:{100 * child["value"] / value:.3f}%">'
        f"{_flame(child, all_samples, kinds, hot, depth + 1)}</div>"
        for child in node["children"]
        if child["value"] / all_samples >= MIN_SHARE and depth < MAX_DEPTH
    )
    label = "Total" if depth == 0 else escape(name.replace("tid:", "Thread "))
    return f'<div class="bar {tone}" title="{label}, {share:.1f}%">{label}</div><div class="row">{children}</div>'


def _source(block: dict) -> str:
    lines = sources.around(block)
    if not lines:
        return f"<pre><b>{block['line']:>5}  {escape(block['code'])}</b></pre>"
    return "<pre>{}</pre>".format(
        "\n".join(
            f"<b>{text}</b>" if line["line"] == block["line"] else text
            for line in lines
            for text in [f"{line['line']:>5}  {escape(line['code'])}"]
        )
    )


def _blockers(rows: list[dict]) -> str:
    """One table row per blocking line, worst first, with its source code."""
    if not rows:
        return ""
    groups: dict[tuple, list[dict]] = {}
    for row in rows:  # already sorted, longest block first
        groups.setdefault((row["coroutine"], row["file"], row["line"]), []).append(row)
    body = "".join(
        f"<tr><td>{escape(group[0]['coroutine'])}() at "
        f"{escape(PureWindowsPath(group[0]['file']).name)}:{group[0]['line']}{_source(group[0])}</td>"
        f'<td class="n">{len(group)}</td><td class="n">{group[0]["duration_ms"]:.1f} ms</td>'
        f'<td class="n">{sum(b["duration_ms"] for b in group):.1f} ms</td></tr>'
        for group in groups.values()
    )
    head = '<th>Line</th><th class="n">Times</th><th class="n">Longest</th><th class="n">In total</th>'
    return f'<h2>Lines that blocked the event loop</h2><div class="scroll"><table><tr>{head}</tr>{body}</table></div>'


def _finding(profile: dict) -> str:
    blocks = profile["blockers"]
    if profile["mode"] == "async":
        return "Asyncio tasks with their full await chains. Blocking lines are only found in the Threads view."
    if not blocks:
        return f"Nothing blocked the event loop for more than {blocker.DEFAULT_THRESHOLD_MS} ms."
    total = sum(b["duration_ms"] for b in blocks)
    times = "once" if len(blocks) == 1 else f"{len(blocks)} times"
    return f"The event loop was blocked {times}, for {total:.0f} ms of {profile['duration']} s in total."


def build(profile: dict) -> str:
    """Return the whole report. Every name and line of code is escaped: it comes from the profiled program."""
    kinds = profile["kinds"]
    stacks = _working_stacks(folded.parse(profile["folded"]), kinds)
    title = escape(profile["name"] or f"PID {profile['pid']}")
    hot = {f"{PureWindowsPath(b['file']).name}:{b['function']}" for b in profile["blockers"]}
    if stacks:
        rows = "".join(
            f'<tr><td><code>{escape(row["function"])}</code></td><td class="n">{row["self_pct"]}%</td></tr>'
            for row in folded.top_functions(stacks)
        )
        work = (
            f'<div class="scroll"><div class="flame">{_flame(folded.to_tree(stacks), stacks.total(), kinds, hot)}</div>'
            "</div><p class='soft'>Wider means more time. Waiting for work is left out."
            " Point at a bar to read its name and share.</p>"
            f'<h2>Busiest functions</h2><table><tr><th>Function</th><th class="n">Time in it</th></tr>{rows}</table>'
        )
    else:
        work = "<p>The app only waited for work during this recording.</p>"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}, TachyonPulse report</title><style>{STYLE}</style></head><body>
<h1>{title}</h1>
<p class="soft">PID {profile["pid"]}, {profile["duration"]} s, {escape(profile["mode"])} view,
recorded {escape(profile["created_at"].replace("T", " ").replace("+00:00", " UTC"))}</p>
<p class="finding">{_finding(profile)}</p>
{_blockers(profile["blockers"])}
<h2>What the app worked on</h2>
{work}
<p class="soft">Made by TachyonPulse, recording {profile["id"]}.</p>
</body></html>
"""
