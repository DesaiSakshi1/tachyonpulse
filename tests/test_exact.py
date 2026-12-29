"""The exact detector: the probe on its own (in this process), and placed into a real running app."""

import asyncio
import json
import sys
import time

import pytest

from tachyonpulse import exact, probe, recorder, sampler, storage

NOW = time.time


async def sleeper():
    time.sleep(0.03)


async def middle():
    await sleeper()


async def outer():
    await middle()


async def polite():
    await asyncio.sleep(0.03)


async def broken():
    time.sleep(0.03)
    raise ValueError


async def resumed():
    await asyncio.sleep(0)
    time.sleep(0.03)


async def cancelled():
    try:
        await asyncio.sleep(5)
    except asyncio.CancelledError:
        time.sleep(0.03)


async def many_lines():
    total = 0
    for number in range(1_000_000):
        total += number
    return total


async def cancel_it():
    task = asyncio.create_task(cancelled())
    await asyncio.sleep(0)
    task.cancel()
    await task


def probe_while(work, tmp_path, seconds=0.4):
    """Run the probe here, in the test process, while `work` runs. Returns {coroutine: block}."""
    output = tmp_path / "blocks.json"

    async def main():
        probe.start(seconds, 20, str(output), NOW() + 5)
        try:
            await work()
        except ValueError:
            pass
        while not output.exists():
            await asyncio.sleep(0.02)

    asyncio.run(main())
    blocks = json.loads(output.read_text())["blocks"]
    output.unlink()
    # On a busy computer main() itself can be held up. It is only the helper here, so it is left out.
    return {block["coroutine"]: block for block in blocks if not block["coroutine"].endswith(".main")}


@pytest.mark.parametrize(
    ("work", "guilty"),
    [
        (outer, "sleeper"),  # not outer or middle: they only waited for it
        (broken, "broken"),
        (resumed, "resumed"),
        (cancel_it, "cancelled"),
        (many_lines, "many_lines"),
    ],
)
def test_only_the_coroutine_that_blocks_is_reported(work, guilty, tmp_path):
    for _ in range(2):  # a second probe in the same app must see the same
        found = probe_while(work, tmp_path)
        assert list(found) == [guilty]
        assert 20 < found[guilty]["duration_ms"] < 2000


def test_waiting_politely_is_not_a_block(tmp_path):
    assert probe_while(polite, tmp_path) == {}


def test_the_slow_line_is_named(tmp_path):
    line = resumed.__code__.co_firstlineno + 2
    assert probe_while(resumed, tmp_path)["resumed"]["line"] == line


def test_probe_cleans_up_and_does_nothing_when_it_is_late(tmp_path):
    probe_while(outer, tmp_path)
    assert sys.monitoring.get_tool(sys.monitoring.PROFILER_ID) is None
    probe.start(1, 20, str(tmp_path / "late.json"), NOW() - 1)
    assert sys.monitoring.get_tool(sys.monitoring.PROFILER_ID) is None


def test_probe_says_when_no_slot_is_free(tmp_path):
    output = tmp_path / "full.json"
    taken = [n for n in (2, 3, 4) if sys.monitoring.get_tool(n) is None]
    for tool in taken:
        sys.monitoring.use_tool_id(tool, "other")
    try:
        probe.start(1, 20, str(output), NOW() + 5)
    finally:
        for tool in taken:
            sys.monitoring.free_tool_id(tool)
    assert "slot" in json.loads(output.read_text())["error"]


def test_real_app_gives_exact_times_and_a_normal_flamegraph(target_pid):
    profile = storage.get_profile(recorder.record(target_pid, duration=2, mode="exact"))
    assert (profile["mode"], profile["detector"]) == ("threads", "monitoring")
    assert "target.py:hidden" in profile["folded"]
    assert len(profile["blockers"]) > 10
    for block in profile["blockers"]:
        assert (block["coroutine"], block["code"]) == ("hidden", "time.sleep(0.05)")
        assert 49 < block["duration_ms"] < 80


def test_missing_process_is_explained():
    with pytest.raises(sampler.SamplerError, match="exact detector"):
        exact.find_blockers(999_999, 1, 20)


def test_app_that_never_runs_the_probe_is_explained(monkeypatch):
    monkeypatch.setattr(sys, "remote_exec", lambda *_: None)
    monkeypatch.setattr(exact, "START_SECONDS", 0)
    with pytest.raises(sampler.SamplerError, match="did not run"):
        exact.find_blockers(7, 0.1, 20)
