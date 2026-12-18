"""Comparing two recordings: which functions take a bigger share of the time than before."""

import pytest
from fastapi.testclient import TestClient

from tachyonpulse import cli, diff, folded, server, storage

BEFORE = "tid:1;app.py:main:1;app.py:fast:2 90\ntid:1;app.py:main:1;app.py:slow:5 10"
# Twice as many samples (a longer recording), and `slow` now takes half the time.
AFTER = "tid:1;app.py:main:1;app.py:fast:2 100\ntid:1;app.py:main:1;app.py:slow:7 100"


def test_functions_compare_by_share_not_by_raw_samples():
    rows = diff.compare_functions(folded.parse(BEFORE), folded.parse(AFTER))
    assert rows[0] == {"function": "app.py:slow", "before_pct": 10.0, "after_pct": 50.0, "change_pct": 40.0}
    assert rows[-1] == {"function": "app.py:fast", "before_pct": 90.0, "after_pct": 50.0, "change_pct": -40.0}


def test_unchanged_functions_are_left_out():
    assert diff.compare_functions(folded.parse(BEFORE), folded.parse(BEFORE)) == []


def test_new_function_counts_from_zero():
    (row,) = [
        r
        for r in diff.compare_functions(folded.parse(BEFORE), folded.parse(BEFORE + "\ntid:1;app.py:new:1 100"))
        if r["function"] == "app.py:new"
    ]
    assert (row["before_pct"], row["after_pct"]) == (0.0, 50.0)


def test_tree_marks_each_bar_with_its_change():
    tree = diff.compare_tree(folded.parse(BEFORE), folded.parse(AFTER))
    main = tree["children"][0]["children"][0]
    changes = {child["name"]: child["change_pct"] for child in main["children"]}
    assert changes == {"app.py:fast": -40.0, "app.py:slow": 40.0}
    assert tree["change_pct"] == 0.0 and tree["value"] == 200


@pytest.fixture
def two_profiles():
    return storage.save_profile(1, 5, "threads", BEFORE), storage.save_profile(1, 5, "threads", AFTER)


def test_api_compares_two_saved_profiles(two_profiles):
    before, after = two_profiles
    client = TestClient(server.app, base_url="http://127.0.0.1")
    result = client.get("/api/diff", params={"before": before, "after": after}).json()
    assert (result["before"]["id"], result["after"]["id"]) == (before, after)
    assert result["functions"][0]["function"] == "app.py:slow"
    assert result["tree"]["value"] == 200


def test_api_refuses_unknown_or_mixed_profiles(two_profiles):
    before, _ = two_profiles
    async_id = storage.save_profile(1, 5, "async", AFTER)
    client = TestClient(server.app, base_url="http://127.0.0.1")
    assert client.get("/api/diff", params={"before": before, "after": 99}).status_code == 404
    response = client.get("/api/diff", params={"before": before, "after": async_id})
    assert response.status_code == 422 and "same mode" in response.json()["detail"]


def test_cli_prints_the_biggest_change_first(two_profiles, capsys):
    assert cli.main(["diff", *map(str, two_profiles)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert "app.py:slow" in lines[1] and "+40.0" in lines[1]


def test_threads_match_by_what_they_run_not_by_their_id():
    # Thread ids change every time the app starts, so a new run must still line up with the old one.
    old = folded.parse("tid:7;main.py:run:1;app.py:fast:2 50\ntid:8;threading.py:run:1;app.py:work:3 50")
    new = folded.parse("tid:3;main.py:run:1;app.py:fast:2 50\ntid:4;threading.py:run:1;app.py:work:3 50")
    tree = diff.compare_tree(old, new)
    pending = [tree]
    while pending:
        node = pending.pop()
        assert node["change_pct"] == 0.0, node["name"]
        pending.extend(node["children"])
