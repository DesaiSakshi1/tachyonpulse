"""System test: use the finished program as a person does, by typing its commands while the demo app is running."""

import json
import os
import socket
import subprocess
import sys
import threading
import time
from contextlib import contextmanager, suppress
from urllib.error import URLError
from urllib.request import urlopen

import pytest

from tachyonpulse import storage

# The sleep and the JSON by their line of code. For /cpu one detector names the call and the other the line inside it.
BUGS = ("time.sleep(0.05)", "json.loads(BIG_JSON)", "cpu() blocked at")


def free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def get(url):
    with urlopen(url, timeout=20) as answer:
        return answer.read()


@contextmanager
def running(*command, url):
    """Start a Python server, wait until `url` answers, and stop it at the end."""
    process = subprocess.Popen([sys.executable, "-m", *command], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _attempt in range(100):
            try:
                get(url)
                break
            except URLError:
                time.sleep(0.2)
        yield
    finally:
        stop(process)


def stop(process):
    if sys.platform == "win32":  # a venv's python.exe starts the real Python as a child, so stop both
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)], capture_output=True)
    process.kill()
    process.wait()


@pytest.fixture(scope="module")
def demo():
    """The demo app with visitors on its slow pages. Gives its address and PID."""
    port = free_port()
    address, done = f"http://127.0.0.1:{port}", threading.Event()

    def visit():
        while not done.is_set():
            for page in ("blocking", "json-heavy", "cpu", "leak", "fast"):
                get(f"{address}/{page}")
                time.sleep(0.02)

    with running("uvicorn", "target_app.app:app", "--port", str(port), url=f"{address}/health"):
        visitor = threading.Thread(target=visit)
        visitor.start()
        yield address, str(json.loads(get(f"{address}/health"))["pid"])
        done.set()
        visitor.join()


def tachyonpulse(*arguments):
    """Run one command in a new process and return its exit code and everything it printed."""
    result = subprocess.run(
        [sys.executable, "-m", "tachyonpulse", *arguments], capture_output=True, text=True, encoding="utf-8", timeout=60
    )
    return result.returncode, result.stdout + result.stderr


def test_every_planted_bug_is_found_and_every_command_works(demo, tmp_path):
    _address, pid = demo
    for number, mode in enumerate(([], ["--exact"], ["--light"], ["--async-aware"]), 1):
        code, text = tachyonpulse("record", pid, "-d", "3", *mode)
        assert (code, f"Saved profile {number}" in text) == (0, True), text
        if mode != ["--async-aware"]:
            assert [bug for bug in BUGS if bug not in text] == [], text
    # the coroutine that waits for the slow json.loads()
    assert "user_service" in tachyonpulse("top", "4", "-n", "500")[1]

    assert "app.py" in tachyonpulse("top", "1")[1]
    assert "blocking() blocked at" in tachyonpulse("blockers", "1")[1]
    assert "change" in tachyonpulse("diff", "1", "2")[1]
    for name, start in (("a.pdf", b"%PDF"), ("a.html", b"<!")):
        assert tachyonpulse("report", "1", "-o", str(tmp_path / name))[0] == 0
        assert (tmp_path / name).read_bytes().startswith(start)
    assert tachyonpulse("attach", pid, "-d", "1", "-o", str(tmp_path / "raw.txt"))[0] == 0
    assert "app.py" in (tmp_path / "raw.txt").read_text(encoding="utf-8")
    code, text = tachyonpulse("snapshot", pid)
    assert code == 0 and "Saved snapshot 1" in text
    assert "background_worker" in str(storage.get_snapshot(1))  # the worker thread is in the saved snapshot too


@pytest.mark.parametrize(
    ("arguments", "code", "message"),
    [
        (["record", "999999", "-d", "1"], 1, "Could not record PID 999999"),
        (["snapshot", "999999"], 1, "999999"),
        (["record", "abc"], 2, "invalid int value"),
        (["record", "1", "-d", "0"], 2, "must be positive"),
        (["record", "1", "--exact", "--light"], 2, "choose only one"),
        (["top", "7"], 2, "no profile with id 7"),
        (["diff", "7", "8"], 2, "no profile with id 7"),
        (["watch", "1", "--url", "http://example.com/"], 1, "computer"),
        ([], 2, "usage"),
    ],
)
def test_wrong_input_gives_a_clear_message_and_no_traceback(arguments, code, message):
    result, text = tachyonpulse(*arguments)
    assert (result, message in text, "Traceback" in text) == (code, True, False), text


def test_the_server_starts_and_sees_the_demo_app(demo):
    port = free_port()
    with running("tachyonpulse", "serve", "--port", str(port), url=f"http://127.0.0.1:{port}/api/profiles"):
        apps = json.loads(get(f"http://127.0.0.1:{port}/api/processes"))
    assert demo[1] in {str(app["pid"]) for app in apps}


def visit_hang(address):
    with suppress(OSError):  # the app is stopped before it can answer
        get(f"{address}/hang")


def test_watch_saves_a_snapshot_when_the_app_hangs():
    port = free_port()
    address = f"http://127.0.0.1:{port}"
    with running("uvicorn", "target_app.app:app", "--port", str(port), url=f"{address}/health"):
        pid = str(json.loads(get(f"{address}/health"))["pid"])
        watch = subprocess.Popen(
            [sys.executable, "-m", "tachyonpulse", "watch", pid, "--url", f"{address}/health", "--timeout", "1"],
            stdout=subprocess.PIPE, text=True, env=os.environ | {"PYTHONUNBUFFERED": "1"},
        )  # fmt: skip
        try:
            threading.Thread(target=visit_hang, args=(address,), daemon=True).start()
            lines = []
            while not any("stock_lock.acquire" in line for line in lines):
                line = watch.stdout.readline()
                assert line, "".join(lines)  # the watch ended without naming the lock
                lines.append(line)
        finally:
            stop(watch)
