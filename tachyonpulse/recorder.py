"""One recording from start to finish: sample, analyse, save. Used by the CLI, the server and the live view."""

from concurrent.futures import ThreadPoolExecutor
from typing import NamedTuple

import psutil

from tachyonpulse import blocker, exact, folded, processes, sampler, sources, storage

DEFAULT_SECONDS = 10
BUSY_PERCENT = 60  # from here on, calculations looked at least a third slower (docs/BENCHMARKS.md)


class Capture(NamedTuple):
    """What one run of the profiler found."""

    folded: str
    blockers: list[dict]
    kinds: dict[str, str]  # {function: "own" | "library" | "python"}; empty when the paths are not known
    computer_busy: float  # processor use of the whole computer while sampling, in percent


def capture(
    pid: int,
    duration: int,
    mode: str = "threads",
    threshold_ms: float = blocker.DEFAULT_THRESHOLD_MS,
) -> Capture:
    """Sample `pid` and analyse the result without saving it.

    threads: every thread, plus event-loop blockers (needs timestamps)
    light:   the same as threads with a tenth of the samples, for apps that serve real users
    exact:   the same as threads, but the blockers are measured inside the app with sys.monitoring
    async:   asyncio tasks with their full await chains, in a format without timestamps or folders
    Tachyon cannot do threads and async in one run.
    """
    psutil.cpu_percent()  # starts the measurement; the next call in this thread returns the average since now
    if mode == "async":
        stacks = sampler.record_async(pid, duration)
        return Capture(stacks, [], {}, psutil.cpu_percent())
    with ThreadPoolExecutor(max_workers=1) as background:
        measured = background.submit(exact.find_blockers, pid, duration, threshold_ms) if mode == "exact" else None
        rate = sampler.LIGHT_RATE_HZ if mode == "light" else sampler.SAMPLE_RATE_HZ
        timeline = sampler.record_threads(pid, duration, rate)
        computer_busy = psutil.cpu_percent()
        blocks = measured.result() if measured else blocker.find_blockers(timeline, threshold_ms)
    return Capture(folded.from_timeline(timeline), blocks, sources.kinds(timeline), computer_busy)


def record(
    pid: int,
    duration: int = DEFAULT_SECONDS,
    mode: str = "threads",
    threshold_ms: float = blocker.DEFAULT_THRESHOLD_MS,
) -> int:
    """Record `pid`, save the result and return the new profile id."""
    name = processes.name_of(pid)  # before recording: the app may stop while we watch it
    found = capture(pid, duration, mode, threshold_ms)
    saved_mode = "async" if mode == "async" else "threads"
    detector = {"exact": "monitoring", "light": "light"}.get(mode, "samples")
    return storage.save_profile(
        pid,
        duration,
        saved_mode,
        found.folded,
        found.blockers,
        name=name,
        kinds=found.kinds,
        detector=detector,
        computer_busy=found.computer_busy,
    )


def busy_warning(profile: dict) -> str:
    """Say when the computer was too busy to trust the times of `profile`, or return ""."""
    busy = profile["computer_busy"]  # None for recordings made before this was measured
    if busy is None or busy < BUSY_PERCENT:
        return ""
    return (
        f"This computer was {busy:.0f}% busy during the recording, so calculations can look much slower than they are. "
        "If other programs caused it, close them and record again."
    )
