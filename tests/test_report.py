"""The PDF and HTML reports: right content, printable, and safe with names from an unknown program."""

import re
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader

from tachyonpulse import cli, report, report_html, server, storage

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
LOOP = "tid:1;base_events.py:BaseEventLoop.run_forever:600"
WAIT, WORK = f"{LOOP};selectors.py:EpollSelector.select:4", f"{LOOP};app.py:fast:5"
KINDS = {"app.py:main": "own", "app.py:blocking": "own", "app.py:tiny": "own", "events.py:Handle._run": "python"}


def save(**changes):
    options = {"pid": 42, "duration": 5, "mode": "threads", "folded": FOLDED, "blockers": [BLOCK, BLOCK]} | changes
    return storage.save_profile(**options)


def read(pdf):
    """The text of every page, with line breaks as spaces."""
    return " ".join(" ".join(page.extract_text() for page in PdfReader(BytesIO(pdf)).pages).split())


def report_text(**changes):
    return read(report.build(storage.get_profile(save(**changes))))


def test_report_shows_the_blocking_line_and_only_working_time():
    text = report_text(name="shop.py", kinds=KINDS)
    assert "blocked 2 times, for 100.0 ms of 5 s, by 1 line of code" in text
    assert "time.sleep(0.05)" in text and "await asyncio.sleep()" in text
    assert "app.py:blocking 75.0%" in text  # 30 of 40 working samples; 900 waiting ones are left out
    assert "_poll" not in text and "Handle._run" not in text


def test_report_is_an_a4_document_with_contents_and_page_numbers():
    reader = PdfReader(BytesIO(report.build(storage.get_profile(save(name="shop.py", kinds=KINDS)))))
    assert [round(side) for side in reader.pages[0].mediabox[2:]] == [595, 842]
    assert "shop.py" in reader.metadata.title
    assert f"Page {len(reader.pages)} of {len(reader.pages)}" in reader.pages[-1].extract_text()
    assert "Executive summary" in reader.pages[1].extract_text()
    assert any(getattr(entry, "title", "") == "Findings" for entry in reader.outline)


def test_report_uses_only_black_and_white():
    """Offices rarely print in colour, and grey comes out as dots."""
    blocks = [{**BLOCK, "duration_ms": ms} for ms in (20.0, 50.0, 200.0)]  # every priority
    reader = PdfReader(BytesIO(report.build(storage.get_profile(save(blockers=blocks, kinds=KINDS)))))
    drawing = b"\n".join(page.get_contents().get_data() for page in reader.pages)
    colours = re.findall(rb"([\d.]+(?: [\d.]+)*) (?:rg|RG|g|G|k|K)\b", drawing)
    assert colours and {part for colour in colours for part in colour.split()} <= {b"0", b"1"}
    assert {len(colour.split()) for colour in colours} <= {1, 3}
    assert all(len(set(colour.split())) == 1 for colour in colours)


def test_a_sleeping_worker_thread_does_not_count_as_work():
    loop = "tid:1;base_events.py:BaseEventLoop.run_forever:688;app.py:blocking:62 30"
    text = report_text(folded=f"{loop}\ntid:2;app.py:worker:25 900", kinds=KINDS)
    assert "app.py:blocking 100.0%" in text
    assert "worker" not in text


@pytest.mark.parametrize("evil", ["<b>bold</i><img src='C:/x'/>", "नमस्ते 日本 \x00", "x" * 100_000, ""])
def test_strange_names_and_code_are_only_text(evil):
    block = {**BLOCK, "code": evil, "coroutine": evil, "file": evil, "function": evil}
    text = report_text(name=evil, folded=f"tid:1;{evil}:3 5", blockers=[block])
    assert "Executive summary" in text
    if "<b>" in evil:
        assert "<b>bold</i>" in text


def test_very_deep_calls_and_many_findings_still_fit():
    deep = "tid:1;" + ";".join(f"app.py:f{n}:1" for n in range(500)) + " 9"
    text = report_text(folded=deep, blockers=[{**BLOCK, "line": 1000 + n} for n in range(20)])
    assert "20. blocking()" in text and "deeper than 40 levels" in text


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"blockers": []}, "ran no asyncio event loop"),
        ({"blockers": [], "folded": f"{WAIT} 1\n{WORK} 1"}, "Nothing blocked the event loop"),
        ({"mode": "async", "blockers": []}, "await chains"),
        ({"folded": "tid:1;selectors.py:EpollSelector.select:4 9"}, "only waited for work"),
        ({"blockers": [BLOCK]}, "blocked once"),
        ({"blockers": [{**BLOCK, "duration_ms": 1500.0}]}, "highest priority: High"),
        ({"blockers": [{**BLOCK, "code": "total = add(numbers)"}]}, "use a process pool"),
        ({"blockers": [{**BLOCK, "start_ms": 1.0}]}, "For 1% of the time, nobody could get an answer"),
        ({"blockers": [{**BLOCK, "start_ms": 9000.0}]}, "Executive summary"),  # a block after the planned end
        ({"detector": "light"}, "about 100 samples a second"),
        ({"detector": "monitoring"}, "probe ran inside it"),
        ({"computer_busy": 91.0}, "This computer was 91% busy"),
        ({"computer_busy": 91.0, "blockers": []}, "This computer was 91% busy"),
        ({"computer_busy": 12.0}, "12% busy on average"),
        ({}, "Not measured"),
        ({"blockers": [], "folded": f"{WAIT} 995\n{WORK} 5"}, "was hardly used"),
        ({"blockers": [], "folded": f"{WAIT} 990\n{WORK} 10"}, "Nothing blocked the event loop"),
    ],
)
def test_report_for_other_recordings(changes, expected):
    assert expected in report_text(**changes)


def test_api_sends_the_report_as_a_pdf_download():
    client = TestClient(server.app, base_url="http://127.0.0.1")
    response = client.get(f"/api/profiles/{save()}/report")
    assert response.headers["content-type"] == "application/pdf"
    assert ".pdf" in response.headers["content-disposition"]
    assert response.content.startswith(b"%PDF")
    assert client.get("/api/profiles/99/report").status_code == 404


def test_cli_writes_the_report_to_a_file(tmp_path, capsys):
    output = tmp_path / "slow.pdf"
    assert cli.main(["report", str(save()), "-o", str(output)]) == 0
    assert "app.py, line 62" in read(output.read_bytes())
    assert str(output) in capsys.readouterr().out


def html_report(**changes):
    return report_html.build(storage.get_profile(save(**changes)))


def test_html_report_shows_the_blocking_line_and_only_working_time():
    html = html_report(name="shop.py", kinds=KINDS)
    assert "blocked 2 times, for 100 ms of 5 s" in html
    assert "time.sleep(0.05)" in html and "await asyncio.sleep()" in html
    assert 'title="app.py:blocking, 75.0%"' in html
    assert "_poll" not in html and "Handle._run" not in html


def test_names_and_code_cannot_run_in_the_html_report():
    evil = "<script>alert(1)</script>"
    block = {**BLOCK, "code": evil, "coroutine": evil}
    assert "<script" not in html_report(name=evil, folded=f"tid:1;{evil}:3 5", blockers=[block])


@pytest.mark.parametrize(
    ("changes", "text"),
    [
        ({"blockers": []}, "ran no asyncio event loop"),
        ({"blockers": [], "folded": f"{WAIT} 1\n{WORK} 1"}, "Nothing blocked the event loop"),
        ({"blockers": [], "folded": f"{WAIT} 995\n{WORK} 5"}, "hardly used"),
        ({"mode": "async", "blockers": []}, "await chains"),
        ({"folded": "tid:1;selectors.py:EpollSelector.select:4 9"}, "only waited for work"),
        ({"blockers": [BLOCK]}, "blocked once"),
        ({"computer_busy": 92.0}, "92% busy"),
    ],
)
def test_html_report_for_other_recordings(changes, text):
    assert text in html_report(**changes)


def test_html_report_downloads_from_the_api_and_the_command_line(tmp_path):
    client = TestClient(server.app, base_url="http://127.0.0.1")
    response = client.get(f"/api/profiles/{save()}/report?form=html")
    assert response.headers["content-type"].startswith("text/html")
    assert ".html" in response.headers["content-disposition"]
    assert client.get(f"/api/profiles/{save()}/report?form=exe").status_code == 422
    output = tmp_path / "slow.html"
    assert cli.main(["report", str(save()), "-o", str(output)]) == 0
    assert "app.py:62" in output.read_text(encoding="utf-8")
