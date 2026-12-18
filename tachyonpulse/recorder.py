"""One recording from start to finish: sample, analyse, save. Used by the CLI and the server."""

from tachyonpulse import blocker, folded, sampler, storage

DEFAULT_SECONDS = 10


def record(
    pid: int,
    duration: int = DEFAULT_SECONDS,
    mode: str = "threads",
    threshold_ms: float = blocker.DEFAULT_THRESHOLD_MS,
) -> int:
    """Record `pid`, save the result and return the new profile id.

    threads: every thread, plus event-loop blockers (needs timestamps)
    async:   asyncio tasks with their full await chains
    Tachyon cannot do both in one run.
    """
    if mode == "async":
        return storage.save_profile(pid, duration, mode, sampler.record_async(pid, duration))
    timeline = sampler.record_threads(pid, duration)
    blockers = blocker.find_blockers(timeline, threshold_ms)
    return storage.save_profile(pid, duration, mode, folded.from_timeline(timeline), blockers)
