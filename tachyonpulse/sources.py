"""Where code comes from: your own files, an installed library, or Python itself."""

import linecache
import re
import sysconfig

from tachyonpulse import folded
from tachyonpulse.sampler import Timeline

LIBRARY = re.compile(r"[\\/](site|dist)-packages[\\/]")
# The second half covers a target that runs on another Python installation than TachyonPulse.
PYTHON = re.compile(rf"{re.escape(sysconfig.get_path('stdlib'))}[\\/]|.*[\\/]lib(64)?[\\/]python3\.\d+t?[\\/]", re.I)
LINES_BEFORE, LINES_AFTER = 2, 2


def kind(file: str) -> str:
    """Return "own", "library" or "python" for a file path from a stack frame."""
    if not file or file.startswith("<"):  # built-in and frozen modules have no real file
        return "python"
    if LIBRARY.search(file):
        return "library"
    return "python" if PYTHON.match(file) else "own"


def kinds(timeline: Timeline) -> dict[str, str]:
    """Return {name in the flamegraph: kind}. Names hold no folder, so when two files clash your own code wins."""
    found: dict[str, str] = {}
    frames = {frame for samples in timeline.values() for _time, stack in samples for frame in stack}
    for frame in frames:
        name = folded.function_name(folded.frame_name(frame))
        if found.get(name) != "own":
            found[name] = kind(frame.file)
    return found


def around(blocker: dict) -> list[dict]:
    """Return the source lines around a blocker, or [] when the file is gone or was edited since the recording."""
    file, line = blocker["file"], blocker["line"]
    linecache.checkcache(file)
    lines = [text.rstrip("\n") for text in linecache.getlines(file)]
    if not blocker["code"] or line > len(lines) or lines[line - 1].strip() != blocker["code"]:
        return []
    first = max(1, line - LINES_BEFORE)
    return [{"line": n, "code": lines[n - 1]} for n in range(first, min(len(lines), line + LINES_AFTER) + 1)]
