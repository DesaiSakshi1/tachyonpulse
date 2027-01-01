"""API and storage together: the server reads what storage saved."""

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

import pytest
from fastapi.testclient import TestClient

from tachyonpulse import server, storage

BLOCK = {
    "coroutine": "blocking",
    "function": "blocking",
    "file": "app.py",
    "line": 62,
    "code": "time.sleep(0.05)",
    "start_ms": 1.0,
    "duration_ms": 50.0,
}


@pytest.fixture
def client():
    return TestClient(server.app, base_url="http://127.0.0.1")


def test_saved_profile_comes_back_with_tree_and_blockers(client):
    profile_id = storage.save_profile(42, 5, "threads", "tid:1;app.py:main:3 10", [BLOCK, BLOCK])
    (row,) = client.get("/api/profiles").json()
    assert (row["id"], row["blockers"], row["longest_ms"]) == (profile_id, 2, 50.0)

    profile = client.get(f"/api/profiles/{profile_id}").json()
    assert profile["tree"]["value"] == 10
    assert profile["top"][0]["function"] == "app.py:main"
    assert profile["blockers"][0]["code"] == "time.sleep(0.05)"


def test_failed_save_leaves_nothing_behind():
    with pytest.raises(sqlite3.ProgrammingError):
        storage.save_profile(42, 5, "threads", "a 1", [{"coroutine": "incomplete"}])
    assert storage.list_profiles() == []


def test_unknown_profile_is_404(client):
    assert client.get("/api/profiles/99").status_code == 404


def test_delete_removes_one_profile_with_its_blockers(client):
    keep = storage.save_profile(1, 5, "threads", "a 1", [BLOCK])
    gone = storage.save_profile(2, 5, "threads", "b 1", [BLOCK, BLOCK])
    assert client.delete(f"/api/profiles/{gone}").status_code == 204
    assert client.get(f"/api/profiles/{gone}").status_code == 404
    assert [p["id"] for p in storage.list_profiles()] == [keep]
    with closing(storage.connect()) as db:
        assert db.execute("SELECT COUNT(*) FROM blockers").fetchone()[0] == 1
    assert client.delete(f"/api/profiles/{gone}").status_code == 404


def test_tachyon_error_reaches_the_user(client, monkeypatch):
    def fail(**_options):
        raise server.SamplerError("process does not exist")

    monkeypatch.setattr(server.recorder, "record", fail)
    response = client.post("/api/profiles", json={"pid": 42})
    assert (response.status_code, response.json()["detail"]) == (422, "process does not exist")


@pytest.mark.parametrize("body", [{"pid": 0}, {"pid": 5, "duration": 999}, {"pid": 5, "mode": "x"}])
def test_bad_input_is_rejected(client, body):
    assert client.post("/api/profiles", json=body).status_code == 422


def test_other_hostnames_are_refused(client):
    assert client.get("/api/profiles", headers={"host": "evil.example"}).status_code == 400


def test_blockers_are_found_through_the_index():
    with closing(storage.connect()) as db:
        plan = db.execute("EXPLAIN QUERY PLAN SELECT * FROM blockers WHERE profile_id = 1").fetchall()
    assert "blockers_by_profile" in str([tuple(row) for row in plan])


def test_blocker_must_belong_to_a_saved_profile():
    with closing(storage.connect()) as db, pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        db.execute(
            "INSERT INTO blockers (profile_id, coroutine, function, file, line, code, start_ms, duration_ms)"
            " VALUES (99, 'c', 'f', 'app.py', 1, 'x', 0, 50)"
        )


@pytest.mark.parametrize(("busy", "warned"), [(None, False), (59.0, False), (60.0, True), (100.0, True)])
def test_times_from_a_busy_computer_come_with_a_warning(client, busy, warned):
    profile_id = storage.save_profile(1, 5, "threads", "a 1", computer_busy=busy)
    warning = client.get(f"/api/profiles/{profile_id}").json()["warning"]
    assert (f"{busy:.0f}% busy" in warning) if warned else warning == ""
    compared = client.get(f"/api/diff?before={profile_id}&after={profile_id}").json()
    assert compared["before"]["warning"] == warning


@pytest.mark.parametrize(
    "url", ["/api/profiles/{0}", "/api/diff?before={0}&after={0}", "/api/profiles/{0}/report?form=html"]
)
def test_recordings_with_very_deep_calls_open(client, url):
    deep = ";".join(f"app.py:f{n}:1" for n in range(900))  # Python stops at 1000 calls unless told otherwise
    profile_id = storage.save_profile(1, 5, "threads", f"tid:1;{deep} 5")
    response = client.get(url.format(profile_id))
    assert response.status_code == 200 and "app.py:f899" in response.text


@pytest.mark.parametrize(("working", "idle"), [(5, True), (10, False)])
def test_a_recording_of_an_unused_app_is_marked_as_idle(client, working, idle):
    loop = "tid:1;base_events.py:BaseEventLoop.run_forever:600"
    stacks = f"{loop};selectors.py:EpollSelector.select:4 {1000 - working}\n{loop};app.py:fast:5 {working}"
    profile_id = storage.save_profile(1, 5, "threads", stacks)
    assert client.get(f"/api/profiles/{profile_id}").json()["idle"] is idle


def test_database_from_an_older_version_is_upgraded_without_losing_recordings(tmp_path, monkeypatch):
    path = tmp_path / "old.db"
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript(storage.SCHEMA)  # the first version: no name, no kinds
        db.execute("INSERT INTO profiles VALUES (1, '2026-12-14T10:00:00+00:00', 42, 5, 'threads', 'a 1')")
    monkeypatch.setenv("TACHYONPULSE_DB", str(path))
    profile = storage.get_profile(1)
    assert (profile["pid"], profile["name"], profile["kinds"]) == (42, "", {})
    assert profile["computer_busy"] is None
    new = storage.save_profile(7, 5, "threads", "a 1", name="shop.py", kinds={"a": "own"})
    assert [row["name"] for row in storage.list_profiles()] == ["shop.py", ""]
    assert storage.get_profile(new)["kinds"] == {"a": "own"}


def test_two_requests_can_upgrade_an_old_database_at_the_same_time(tmp_path, monkeypatch):
    for number in range(10):  # a race: one try alone could pass by luck
        path = tmp_path / f"old{number}.db"
        with closing(sqlite3.connect(path)) as db, db:
            db.executescript(storage.SCHEMA)
        monkeypatch.setenv("TACHYONPULSE_DB", str(path))
        with ThreadPoolExecutor(8) as pool:
            assert list(pool.map(lambda _: storage.list_profiles(), range(8))) == [[]] * 8
