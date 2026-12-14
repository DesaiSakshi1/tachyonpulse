"""Real end-to-end test: attach to a real process and find its hidden 50 ms sleep."""

import subprocess
import sys

import pytest

from tachyonpulse import recorder, storage

TARGET = """
import asyncio, os, time

async def hidden():
    time.sleep(0.05)

async def main():
    print(os.getpid(), flush=True)
    while True:
        await hidden()
        await asyncio.sleep(0.05)

asyncio.run(main())
"""


@pytest.fixture
def target_pid(tmp_path):
    script = tmp_path / "target.py"
    script.write_text(TARGET)
    process = subprocess.Popen([sys.executable, str(script)], stdout=subprocess.PIPE, text=True)
    # Ask the script for its PID: on Windows a venv's python.exe starts the real Python as a child.
    yield int(process.stdout.readline())
    process.kill()


def test_finds_hidden_sleep_in_a_live_process(target_pid):
    profile = storage.get_profile(recorder.record(target_pid, duration=2))
    assert profile["blockers"]
    block = profile["blockers"][len(profile["blockers"]) // 2]
    assert block["code"] == "time.sleep(0.05)"
    assert 40 < block["duration_ms"] < 80


def test_async_mode_shows_the_await_chain(target_pid):
    profile = storage.get_profile(recorder.record(target_pid, duration=1, mode="async"))
    assert "target.py:main:10;target.py:hidden:5" in profile["folded"]
