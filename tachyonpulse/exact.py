"""Exact event-loop blocker detector: measures coroutines with sys.monitoring instead of estimating from samples.

Tachyon only looks at the app from outside. This detector runs a small probe inside it (see probe.py), placed with
sys.remote_exec (PEP 768), so the app still needs no code change and no restart. It is an extra choice, not the
default, because it is the only part of TachyonPulse that touches the app.
"""

import json
import linecache
import sys
import tempfile
import time
from pathlib import Path

from tachyonpulse.sampler import SamplerError

START_SECONDS = 5  # the app runs the probe at its next free moment; a frozen app never does
POLL_SECONDS = 0.05


def _script(seconds: float, threshold_ms: float, output: Path, deadline: float) -> str:
    source = Path(__file__).with_name("probe.py").read_text(encoding="utf-8")
    return f"{source}\n\nstart({seconds!r}, {threshold_ms!r}, {str(output)!r}, {deadline!r})\ndel start\n"


def find_blockers(pid: int, seconds: float, threshold_ms: float) -> list[dict]:
    """Return every time one of the app's own coroutines held the event loop too long, longest first."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        script, output = Path(folder) / "probe.py", Path(folder) / "blocks.json"
        deadline = time.time() + START_SECONDS
        script.write_text(_script(seconds, threshold_ms, output, deadline), encoding="utf-8")
        try:
            sys.remote_exec(pid, str(script))
        except (OSError, RuntimeError) as error:
            raise SamplerError(f"the exact detector could not enter PID {pid}: {error}") from error
        while not output.exists():
            if time.time() > deadline + seconds:
                raise SamplerError(f"PID {pid} did not run the exact detector: it is frozen, or its main thread waits")
            time.sleep(POLL_SECONDS)
        result = json.loads(output.read_text(encoding="utf-8"))
    if "error" in result:
        raise SamplerError(result["error"])
    blocks = [{**b, "code": linecache.getline(b["file"], b["line"]).strip()} for b in result["blocks"]]
    return sorted(blocks, key=lambda block: -block["duration_ms"])
