import subprocess
import sys

import pytest


@pytest.fixture(autouse=True)
def temp_database(tmp_path, monkeypatch):
    """Every test gets its own empty database, never the real one."""
    monkeypatch.setenv("TACHYONPULSE_DB", str(tmp_path / "test.db"))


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
