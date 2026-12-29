"""Folded stacks: one line per unique stack, `frame1;frame2;frame3 count`."""

import re
from collections import Counter
from pathlib import PureWindowsPath

from tachyonpulse.sampler import Frame, Timeline

TOP_LIMIT = 15  # rows in the busiest-functions table
WAITING = re.compile(r"windows_events\.py:IocpProactor\.(_poll|select)|selectors\.py:\w+\.select")
LOOP = "base_events.py:BaseEventLoop.run_forever"
IDLE_PERCENT = 1  # an unused app measured 0.1 to 0.3, one slow request a second 5.5

type Stacks = Counter[tuple[str, ...]]  # {(outermost frame, ..., innermost frame): samples}


def parse(text: str) -> Stacks:
    """Read folded text into a Counter of {(frame, ...): samples}. Repeated stacks are added up."""
    stacks: Stacks = Counter()
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        stack, _, count = line.rpartition(" ")
        if not stack or not count.isdigit():
            raise ValueError(f"line {number} is not 'frame;frame count': {line!r}")
        stacks[tuple(stack.split(";"))] += int(count)
    return stacks


def frame_name(frame: Frame) -> str:
    """Write a frame the way Tachyon's folded output does: 'app.py:cpu:53'."""
    # PureWindowsPath understands both \ and / separators; built-in modules have no file
    return f"{PureWindowsPath(frame.file).name}:{frame.func}:{frame.line}".removeprefix(":")


def from_timeline(timeline: Timeline) -> str:
    """Count the stacks of a timeline and return folded text."""
    stacks: Counter[str] = Counter()
    for tid, samples in timeline.items():
        for _time, frames in samples:
            names = [frame_name(frame) for frame in frames]
            stacks[";".join([f"tid:{tid}", *names])] += 1
    return "\n".join(f"{stack} {count}" for stack, count in stacks.items())


def function_name(frame: str) -> str:
    """Drop the line number: 'app.py:cpu:53' -> 'app.py:cpu'.

    asyncio's automatic task names (Task-1, Task-2, ...) become plain '<task>', so
    a thousand requests draw one bar, not a thousand. Names given by the user stay.
    """
    if frame.startswith("tid:"):
        return frame
    if frame.startswith("<task>:"):
        name = frame.removeprefix("<task>:").rpartition(":")[0]
        return "<task>" if re.fullmatch(r"Task-\d+", name) else f"<task> {name}"
    name, _, line = frame.rpartition(":")
    return name if name and line.isdigit() else frame


def top_functions(stacks: Stacks, limit: int = TOP_LIMIT) -> list[dict]:
    """Return the busiest functions as dicts, sorted by self time.

    self  = samples where the function itself was running (last in the stack)
    total = samples where it was anywhere in the stack (counted once, even if recursive)
    """
    own: Counter[str] = Counter()
    total: Counter[str] = Counter()
    for stack, count in stacks.items():
        names = [function_name(frame) for frame in stack]
        own[names[-1]] += count
        for name in set(names):
            if not name.startswith(("tid:", "<task>")):
                total[name] += count
    samples = sum(stacks.values())
    ranked = sorted(total, key=lambda name: (-own[name], -total[name], name))[:limit]
    return [
        {"function": name, "self": own[name], "total": total[name], "self_pct": round(100 * own[name] / samples, 1)}
        for name in ranked
    ]


def to_tree(stacks: Stacks) -> dict:
    """Convert to the nested {name, value, children} shape that d3-flame-graph draws."""
    root = {"name": "all", "value": 0, "children": {}}
    for stack, count in stacks.items():
        root["value"] += count
        node = root
        for frame in stack:
            name = function_name(frame)
            node = node["children"].setdefault(name, {"name": name, "value": 0, "children": {}})
            node["value"] += count

    pending = [root]  # a loop, not recursion: profiled stacks can be very deep
    while pending:
        node = pending.pop()
        node["children"] = list(node["children"].values())
        pending.extend(node["children"])
    return root


def loop_busy(stacks: Stacks) -> float | None:
    """How much of its time the event loop was working, 0 to 100. None when the recording shows no event loop."""
    total = waiting = 0
    for stack, count in stacks.items():
        names = [function_name(frame) for frame in stack]
        if LOOP in names:
            total += count
            waiting += count * any(WAITING.fullmatch(name) for name in names)
    return 100 * (total - waiting) / total if total else None


def is_idle(stacks: Stacks) -> bool:
    """Whether the event loop did almost nothing, so finding no blocks proves little."""
    busy = loop_busy(stacks)
    return busy is not None and busy < IDLE_PERCENT
