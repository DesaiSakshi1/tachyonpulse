"""The HTML report: right content, one file, and safe with names from an unknown program."""

import pytest
from fastapi.testclient import TestClient

from tachyonpulse import cli, report, server, storage

BLOCK = {
    "coroutine": "blocking",
    "function": "blocking",
    "file": "app.py",
    "line": 62,
    "code": "time.sleep(0.05)",
    "start_ms": 1.0,
    "duration_ms": 50.0,
}
FOLDED = "\n".join(
    [
        "tid:1;app.py:main:3;events.py:Handle._run:9;app.py:blocking:62 30",
        "tid:1;app.py:main:3;windows_events.py:IocpProactor._poll:781 900",
        "tid:1;app.py:main:3;events.py:Handle._run:9;app.py:tiny:70 10",
    ]
)
KINDS = {"app.py:main": "own", "app.py:blocking": "own", "app.py:tiny": "own", "events.py:Handle._run": "python"}


def save(**changes):
    options = {"pid": 42, "duration": 5, "mode": "threads", "folded": FOLDED, "blockers": [BLOCK, BLOCK]} | changes
    return storage.save_profile(**options)


def test_report_shows_the_blocking_line_and_only_working_time():
    html = report.build(storage.get_profile(save(name="shop.py", kinds=KINDS)))
    assert "blocked 2 times, for 100 ms of 5 s" in html
    assert "time.sleep(0.05)" in html
    assert 'title="app.py:blocking, 75.0%"' in html  # 30 of 40 working samples; 900 waiting ones are left out
    assert "_poll" not in html and "Handle._run" not in html


def test_a_sleeping_worker_thread_does_not_count_as_work():
    loop = "tid:1;base_events.py:BaseEventLoop.run_forever:688;app.py:blocking:62 30"
    html = report.build(storage.get_profile(save(folded=f"{loop}\ntid:2;app.py:worker:25 900", kinds=KINDS)))
    assert 'title="app.py:blocking, 100.0%"' in html
    assert "worker" not in html


def test_names_and_code_cannot_run_as_html():
    evil = "<script>alert(1)</script>"
    block = {**BLOCK, "code": evil, "coroutine": evil}
    html = report.build(storage.get_profile(save(name=evil, folded=f"tid:1;{evil}:3 5", blockers=[block])))
    assert "<script" not in html


@pytest.mark.parametrize(
    ("changes", "text"),
    [
        ({"blockers": []}, "Nothing blocked the event loop"),
        ({"mode": "async", "blockers": []}, "await chains"),
        ({"folded": "tid:1;selectors.py:EpollSelector.select:4 9"}, "only waited for work"),
        ({"blockers": [BLOCK]}, "blocked once"),
    ],
)
def test_report_for_other_recordings(changes, text):
    assert text in report.build(storage.get_profile(save(**changes)))


def test_api_sends_the_report_as_a_download():
    client = TestClient(server.app, base_url="http://127.0.0.1")
    response = client.get(f"/api/profiles/{save()}/report")
    assert response.headers["content-type"].startswith("text/html")
    assert "attachment" in response.headers["content-disposition"]
    assert client.get("/api/profiles/99/report").status_code == 404


def test_cli_writes_the_report_to_a_file(tmp_path, capsys):
    output = tmp_path / "slow.html"
    assert cli.main(["report", str(save()), "-o", str(output)]) == 0
    assert "app.py:62" in output.read_text(encoding="utf-8")
    assert str(output) in capsys.readouterr().out
