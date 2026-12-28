"""Live streaming: every few seconds the dashboard gets the newest window of samples over a WebSocket."""

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from tachyonpulse import live, recorder, server
from tachyonpulse.recorder import Capture
from tachyonpulse.sampler import SamplerError

LIVE = "ws://127.0.0.1/api/live"  # the server only answers to this computer
BLOCK = {
    "coroutine": "main",
    "function": "slow",
    "file": "app.py",
    "line": 9,
    "code": "",
    "start_ms": 0,
    "duration_ms": 30,
}
WINDOW = Capture("tid:1;app.py:main:3;app.py:slow:9 30\ntid:1;app.py:main:3 10", [BLOCK], {"app.py:slow": "own"}, 5.0)


@pytest.fixture
def client():
    return TestClient(server.app, base_url="http://127.0.0.1")


def test_snapshot_shows_the_window_and_the_running_total():
    message = live.snapshot(WINDOW, number=3, samples_before=80)
    assert (message["window"], message["samples"], message["total_samples"]) == (3, 40, 120)
    assert message["tree"]["value"] == 40
    assert message["blockers"] == [BLOCK] and message["kinds"] == {"app.py:slow": "own"}


def test_stream_sends_one_message_per_window_until_the_target_stops(client, monkeypatch):
    windows = iter([WINDOW, WINDOW])

    def fake_window(pid, seconds, mode):
        try:
            return next(windows)
        except StopIteration:
            raise SamplerError("process 42 has exited") from None

    monkeypatch.setattr(recorder, "capture", fake_window)
    with client.websocket_connect(f"{LIVE}?pid=42") as socket:
        first, second, last = socket.receive_json(), socket.receive_json(), socket.receive_json()
    assert (first["window"], first["total_samples"]) == (1, 40)
    assert (second["window"], second["total_samples"]) == (2, 80)
    assert last == {"error": "process 42 has exited"}


def test_other_websites_cannot_open_a_stream(client):
    # Browsers do not apply CORS to WebSockets, so the server must check where the page came from.
    with pytest.raises(WebSocketDisconnect) as closed:
        with client.websocket_connect(f"{LIVE}?pid=42", headers={"origin": "https://evil.example"}) as socket:
            socket.receive_json()
    assert closed.value.code == 1008


@pytest.mark.parametrize("query", ["pid=0", "pid=42&mode=memory"])
def test_bad_requests_are_refused(client, query):
    with pytest.raises(WebSocketDisconnect) as closed:
        with client.websocket_connect(f"{LIVE}?{query}") as socket:
            socket.receive_json()
    assert closed.value.code == 1008


def test_stream_from_a_real_process_shows_its_code(client, target_pid):
    with client.websocket_connect(f"{LIVE}?pid={target_pid}") as socket:
        message = socket.receive_json()
    assert message["window"] == 1 and message["samples"] > 0
    assert message["kinds"]["target.py:hidden"] == "own"
    assert any(block["code"] == "time.sleep(0.05)" for block in message["blockers"])  # a live alert


def test_stream_stops_recording_when_the_browser_leaves(client, monkeypatch):
    calls = []

    def endless_window(pid, seconds, mode):
        calls.append(seconds)
        return WINDOW

    monkeypatch.setattr(recorder, "capture", endless_window)
    with client.websocket_connect(f"{LIVE}?pid=42") as socket:
        socket.receive_json()
    # Leaving the block waits for the server to finish, so getting here at all means it stopped.
    # The number of extra windows depends on timing (here they are instant), so it is not checked.
    assert calls
