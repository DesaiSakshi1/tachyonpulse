import pytest

from tachyonpulse.blocker import find_blockers
from tachyonpulse.sampler import Frame, read_timeline

LIB = "C:\\Python\\Lib\\"
LOOP = Frame(LIB + "asyncio\\base_events.py", "BaseEventLoop._run_once", 1)
RUN = Frame(LIB + "asyncio\\events.py", "Handle._run", 94)
FASTAPI = Frame(LIB + "site-packages\\fastapi\\routing.py", "app", 5)
ROUTE = Frame("C:\\app.py", "blocking", 62)
JSON = Frame(LIB + "json\\decoder.py", "raw_decode", 7)

IDLE = (LOOP,)
BLOCKED = (LOOP, RUN, FASTAPI, ROUTE, JSON)


def samples(stack, start, stop):
    return [(time, stack) for time in range(start, stop + 1)]


def test_finds_block_and_names_our_code_not_the_library():
    timeline = {1: samples(IDLE, 0, 9) + samples(BLOCKED, 10, 60) + samples(IDLE, 61, 70)}
    (block,) = find_blockers(timeline, threshold_ms=20)
    assert block["duration_ms"] == 50
    assert (block["coroutine"], block["line"]) == ("blocking", 62)


def test_block_still_running_when_recording_ends():
    assert len(find_blockers({1: samples(BLOCKED, 0, 30)})) == 1


def test_short_work_is_not_reported():
    assert find_blockers({1: samples(BLOCKED, 0, 15) + samples(IDLE, 16, 20) + samples(BLOCKED, 21, 36)}) == []


@pytest.mark.parametrize("stack", [IDLE, (ROUTE, JSON), (LOOP, RUN, FASTAPI)])
def test_idle_loop_worker_threads_and_library_code_are_ignored(stack):
    assert find_blockers({1: samples(stack, 0, 500)}) == []


def test_read_timeline_rebuilds_stacks():
    gecko = {
        "shared": {"stringArray": ["(root)", "main", "app.py", "slow"]},
        "threads": [
            {
                "tid": 5,
                "funcTable": {"name": [1, 3], "fileName": [2, None]},
                "frameTable": {"func": [0, 1], "line": [10, None]},
                "stackTable": {"frame": [0, 1], "prefix": [None, 0]},
                "samples": {"time": [0.0, 1.0], "stack": [1, None]},
            }
        ],
    }
    assert read_timeline(gecko) == {5: [(0.0, (Frame("app.py", "main", 10), Frame("", "slow", 0)))]}
