"""One recording from start to finish: sample, analyse, save. Used by the CLI, the server and the live view."""

from concurrent.futures import ThreadPoolExecutor
from typing import NamedTuple

from tachyonpulse import blocker, exact, folded, processes, sampler, sources, storage

DEFAULT_SECONDS = 10


class Capture(NamedTuple):
    """What one run of the profiler found."""

    folded: str
    blockers: list[dict]
    kinds: dict[str, str]  # {function: "own" | "library" | "python"}; empty when the paths are not known


def capture(
    pid: int,
    duration: int,
    mode: str = "threads",
    threshold_ms: float = blocker.DEFAULT_THRESHOLD_MS,
) -> Capture:
    """Sample `pid` and analyse the result without saving it.

    threads: every thread, plus event-loop blockers (needs timestamps)
    exact:   the same as threads, but the blockers are measured inside the app with sys.monitoring
    async:   asyncio tasks with their full await chains, in a format without timestamps or folders
    Tachyon cannot do threads and async in one run.
    """
    if mode == "async":
        return Capture(sampler.record_async(pid, duration), [], {})
    with ThreadPoolExecutor(max_workers=1) as background:
        measured = background.submit(exact.find_blockers, pid, duration, threshold_ms) if mode == "exact" else None
        timeline = sampler.record_threads(pid, duration)
        blocks = measured.result() if measured else blocker.find_blockers(timeline, threshold_ms)
    return Capture(folded.from_timeline(timeline), blocks, sources.kinds(timeline))


def record(
    pid: int,
    duration: int = DEFAULT_SECONDS,
    mode: str = "threads",
    threshold_ms: float = blocker.DEFAULT_THRESHOLD_MS,
) -> int:
    """Record `pid`, save the result and return the new profile id."""
    name = processes.name_of(pid)  # before recording: the app may stop while we watch it
    found = capture(pid, duration, mode, threshold_ms)
    saved_mode, detector = ("threads", "monitoring") if mode == "exact" else (mode, "samples")
    return storage.save_profile(
        pid, duration, saved_mode, found.folded, found.blockers, name=name, kinds=found.kinds, detector=detector
    )
