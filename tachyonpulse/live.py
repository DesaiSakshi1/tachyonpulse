"""Live view: record short windows back to back and send each one to the dashboard as it finishes.

Each window is a separate short Tachyon run, so the dashboard always shows what the app is doing now.
"""

from tachyonpulse import folded

WINDOW_SECONDS = 2  # the official plan asks for an update every 2 seconds


def snapshot(window_text: str, number: int, total_samples: int) -> dict:
    """One WebSocket message: the newest window as a flamegraph and a top table, plus the running total."""
    stacks = folded.parse(window_text)
    return {
        "window": number,
        "samples": sum(stacks.values()),
        "total_samples": total_samples,
        "top": folded.top_functions(stacks),
        "tree": folded.to_tree(stacks),
    }
