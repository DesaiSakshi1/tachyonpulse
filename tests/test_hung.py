"""Hung-process snapshots: reading dumps, one snapshot per hang, and a real frozen process."""

import itertools
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from fastapi.testclient import TestClient

from tachyonpulse import cli, hung, processes, sampler, server, storage

DUMP = r"""Stack dump for PID 7, thread 11 (idle; most recent call last):
  File "C:\Python\Lib\threading.py", line 1181, in Thread._bootstrap
    self._bootstrap_inner()
  File "shop\jobs.py", line 25, in worker
    time.sleep(0.1)

Stack dump, thread 22 (main thread, idle; most recent call last):
  File "shop\app.py", line 90, in pay
    lock.acquire()
  File ".venv\Lib\site-packages\lib\x.py", line 5, in wait
"""


@pytest.fixture
def client():
    return TestClient(server.app, base_url="http://127.0.0.1")


@pytest.fixture
def fake_dump(monkeypatch):
    monkeypatch.setattr(sampler, "dump", lambda _pid, async_aware=False: "" if async_aware else DUMP)


def test_parse_reads_threads_and_finds_the_line_it_is_stuck_at():
    worker, main = hung.parse(DUMP)
    assert (worker["thread"], len(worker["frames"]), main["state"]) == (11, 2, "main thread, idle")
    assert main["frames"][1] == {
        "file": r".venv\Lib\site-packages\lib\x.py",
        "line": 5,
        "function": "wait",
        "code": "",
        "kind": "library",
    }
    stuck = hung.stuck_at([worker, main])
    assert (stuck["function"], stuck["line"], stuck["code"]) == ("pay", 90, "lock.acquire()")
    assert hung.stuck_at([worker]) is None


def test_parse_reads_tasks_that_have_no_line():
    (task,) = hung.parse(
        'Stack dump for PID 7, thread 1 (task 28; most recent call last):\n  File "<task>", in Task-1\n'
    )
    assert (task["state"], task["frames"][0]["function"], task["frames"][0]["line"]) == ("task 28", "Task-1", 0)


def test_one_snapshot_per_hang(monkeypatch, fake_dump):
    states = iter(["ok", "hung", "hung", "down", "hung", "ok", "hung"])
    monkeypatch.setattr(hung, "ping", lambda *_: (next(states), 1.0))
    watch = hung.Watch(7, "http://127.0.0.1:9/health")
    assert [watch.step()["snapshot"] is not None for _ in range(7)] == [False, True, False, False, False, False, True]


@pytest.mark.parametrize(
    "url", ["http://example.com/", "https://127.0.0.1/", "file:///etc/passwd", "http://127.0.0.1:x/"]
)
def test_only_pages_on_this_computer_are_checked(url):
    with pytest.raises(ValueError):
        hung.check_url(url)


def test_ping_tells_an_answer_from_a_hang_from_a_stopped_app():
    release = threading.Event()

    class Slow(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802  the name http.server looks for
            if self.path == "/hang":
                release.wait(5)
            self.send_error(404)

        def log_message(self, *_):
            pass

    with HTTPServer(("127.0.0.1", 0), Slow) as page:
        threading.Thread(target=page.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{page.server_port}"
        assert hung.ping(f"{base}/missing", 2)[0] == "ok"  # an error page is still an answer
        assert hung.ping(f"{base}/hang", 0.2)[0] == "hung"
        release.set()
        page.shutdown()
    assert hung.ping(base, 0.5)[0] in ("down", "hung")  # Windows may drop the packet instead of refusing


def test_snapshot_is_saved_listed_and_deleted(client, fake_dump):
    created = client.post("/api/snapshots", json={"pid": 7})
    assert created.status_code == 201
    snapshot_id = created.json()["id"]
    (row,) = client.get("/api/snapshots").json()
    assert (row["id"], row["pid"], "threads" in row) == (snapshot_id, 7, False)
    full = client.get(f"/api/snapshots/{snapshot_id}").json()
    assert (full["stuck_at"]["code"], len(full["threads"]), full["tasks"]) == ("lock.acquire()", 2, [])
    assert client.delete(f"/api/snapshots/{snapshot_id}").status_code == 204
    assert client.get(f"/api/snapshots/{snapshot_id}").status_code == 404
    assert client.delete(f"/api/snapshots/{snapshot_id}").status_code == 404


def test_snapshot_of_a_missing_process_explains_why(client):
    response = client.post("/api/snapshots", json={"pid": 999_999})
    assert response.status_code == 422
    assert "No program with PID 999999 is running now" in response.json()["detail"]


def test_watch_sends_checks_and_the_snapshot_over_a_websocket(client, monkeypatch, fake_dump):
    states = itertools.chain(["ok"], itertools.repeat("hung"))
    monkeypatch.setattr(hung, "ping", lambda *_: (next(states), 3.0))
    monkeypatch.setattr(hung, "CHECK_EVERY_SECONDS", 0)
    with client.websocket_connect("ws://127.0.0.1/api/watch?pid=7&url=http://127.0.0.1:9/health") as socket:
        assert socket.receive_json() == {"state": "ok", "ms": 3.0, "snapshot": None}
        assert socket.receive_json()["snapshot"]["stuck_at"]["function"] == "pay"


def test_watch_explains_a_wrong_address(client):
    with client.websocket_connect("ws://127.0.0.1/api/watch?pid=7&url=http://example.com/") as socket:
        assert "on this computer" in socket.receive_json()["error"]


def test_real_frozen_process_shows_its_line(target_pid, capsys):
    """The process is attached to from outside: it has no idea a snapshot was taken."""
    assert cli.main(["snapshot", str(target_pid)]) == 0
    (row,) = storage.list_snapshots()
    snapshot = hung.describe(storage.get_snapshot(row["id"]))
    names = [f["function"] for t in snapshot["threads"] for f in t["frames"]]
    assert "main" in names or "<module>" in names
    assert any(f["function"] == "main" for t in snapshot["tasks"] for f in t["frames"])
    assert "Saved snapshot" in capsys.readouterr().out


def test_listening_port_is_found():
    script = "import socket,sys; s=socket.create_server(('127.0.0.1',0)); print(s.getsockname()[1],flush=True); input()"
    process = subprocess.Popen([sys.executable, "-c", script], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        port = int(process.stdout.readline())
        assert port in [app["port"] for app in processes.list_python()]
    finally:
        process.communicate("\n")


def test_cli_watch_prints_changes_and_the_snapshot(monkeypatch, capsys, fake_dump):
    states = iter(["ok", "ok", "hung"])

    def ping(*_):
        state = next(states, None)
        if state is None:
            raise KeyboardInterrupt  # what Ctrl+C does
        return state, 1.0

    monkeypatch.setattr(hung, "ping", ping)
    monkeypatch.setattr(hung, "CHECK_EVERY_SECONDS", 0)
    assert cli.main(["watch", "7", "--url", "http://127.0.0.1:9/health"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 3  # ok, hung, snapshot: the second "ok" is not repeated
    assert "pay() at" in lines[2] and "lock.acquire()" in lines[2]
    assert cli.main(["watch", "7", "--url", "http://example.com/"]) == 1
