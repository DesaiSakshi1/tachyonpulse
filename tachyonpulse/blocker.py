"""Event-loop blocker detector: finds code that holds the event loop too long.

asyncio runs every piece of work through Handle._run(). If the same coroutine
stays under Handle._run() in sample after sample, nothing else could run in
that time. The time between the first and last of those samples is the block.

shortcut: works from 1 ms samples, so two blocks of the same coroutine with no
sample in between are merged; use sys.monitoring when exact times are needed.
"""

import linecache
from collections import Counter
from pathlib import PureWindowsPath

from tachyonpulse.sampler import Frame, Timeline

# Longer than this and the event loop counts as blocked. 20 ms is a noticeable delay for a web request.
DEFAULT_THRESHOLD_MS = 20


def _app_frames(frames: tuple[Frame, ...]) -> tuple[Frame, ...]:
    """Return the target's own frames running under Handle._run (no asyncio, no libraries)."""
    for index, frame in enumerate(frames):
        if frame.func == "Handle._run":
            stdlib = str(PureWindowsPath(frame.file).parent.parent)  # .../Lib/asyncio/events.py -> .../Lib
            return tuple(
                f
                for f in frames[index + 1 :]
                if f.file
                and not f.file.startswith("<")
                and "site-packages" not in f.file
                and not str(PureWindowsPath(f.file)).startswith(stdlib)
            )
    return ()


def _describe(run: list[tuple[float, tuple[Frame, ...]]]) -> dict:
    """Summarise one block from its [(time, app_frames), ...] samples."""
    culprit = Counter(frames[-1] for _time, frames in run).most_common(1)[0][0]
    return {
        "coroutine": run[0][1][0].func,
        "function": culprit.func,
        "file": culprit.file,
        "line": culprit.line,
        "code": linecache.getline(culprit.file, culprit.line).strip(),
        "start_ms": round(run[0][0], 1),
        "duration_ms": round(run[-1][0] - run[0][0], 1),
    }


def find_blockers(timeline: Timeline, threshold_ms: float = DEFAULT_THRESHOLD_MS) -> list[dict]:
    """Return every block longer than `threshold_ms`, longest first."""
    blocks = []
    for samples in timeline.values():
        run = []
        for time, frames in [*samples, (0, ())]:  # the empty sample at the end closes the last run
            app = _app_frames(frames)
            same = run and app and app[0][:2] == run[0][1][0][:2]  # same file and coroutine
            if not same:
                if run and run[-1][0] - run[0][0] > threshold_ms:
                    blocks.append(_describe(run))
                run = []
            if app:
                run.append((time, app))
    return sorted(blocks, key=lambda block: -block["duration_ms"])
