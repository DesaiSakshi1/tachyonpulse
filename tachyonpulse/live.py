"""Live view: record short windows back to back and send each one to the dashboard as it finishes.

Each window is a separate short Tachyon run, so the dashboard always shows what the app is doing now.
"""

from tachyonpulse import folded
from tachyonpulse.recorder import Capture

WINDOW_SECONDS = 2  # the official plan asks for an update every 2 seconds


def snapshot(capture: Capture, number: int, samples_before: int) -> dict:
    """One WebSocket message: the newest window as a flamegraph, its blockers, and the running total."""
    stacks = folded.parse(capture.folded)
    samples = sum(stacks.values())
    return {
        "window": number,
        "samples": samples,
        "total_samples": samples_before + samples,
        "blockers": capture.blockers,
        "kinds": capture.kinds,
        "tree": folded.to_tree(stacks),
    }
