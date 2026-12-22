"""One recording from start to finish: sample, analyse, save. Used by the CLI, the server and the live view."""

from typing import NamedTuple

from tachyonpulse import blocker, folded, processes, sampler, sources, storage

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
    async:   asyncio tasks with their full await chains, in a format without timestamps or folders
    Tachyon cannot do both in one run.
    """
    if mode == "async":
        return Capture(sampler.record_async(pid, duration), [], {})
    timeline = sampler.record_threads(pid, duration)
    return Capture(
        folded.from_timeline(timeline), blocker.find_blockers(timeline, threshold_ms), sources.kinds(timeline)
    )


def record(
    pid: int,
    duration: int = DEFAULT_SECONDS,
    mode: str = "threads",
    threshold_ms: float = blocker.DEFAULT_THRESHOLD_MS,
) -> int:
    """Record `pid`, save the result and return the new profile id."""
    name = processes.name_of(pid)  # before recording: the app may stop while we watch it
    found = capture(pid, duration, mode, threshold_ms)
    return storage.save_profile(pid, duration, mode, found.folded, found.blockers, name=name, kinds=found.kinds)
