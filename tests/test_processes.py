"""The process picker: which Python apps are running, under names a person recognises."""

import pytest
from fastapi.testclient import TestClient

from tachyonpulse import processes, server


@pytest.mark.parametrize(
    ("cmdline", "label"),
    [
        (["python", "-m", "target_app.app"], "target_app.app"),
        (["python", "-X", "dev", "-u", r"C:\shop\main.py", "--token", "secret"], "main.py"),
        (["python", "/srv/shop/main.py"], "main.py"),
        (["python", "-c", "print('secret')"], "python -c"),
        (["python", "-m", "uvicorn", "--reload", "shop.main:app", "--port", "80"], "shop.main:app"),
        (["python", r"C:\venv\Scripts\uvicorn.exe", "shop.main:app"], "shop.main:app"),
        (["python", "-m", "uvicorn", "--factory"], "uvicorn"),
        (["python"], "python"),
        ([], "python"),
    ],
)
def test_label_names_the_program_and_never_its_arguments(cmdline, label):
    assert processes.label(cmdline) == label


def test_running_app_is_listed_once_and_we_are_not(target_pid):
    rows = TestClient(server.app, base_url="http://127.0.0.1").get("/api/processes").json()
    targets = [row for row in rows if row["name"] == "target.py"]
    # A Windows venv starts python.exe twice; only the one that runs the code can be recorded.
    assert [row["pid"] for row in targets] == [target_pid]
    assert targets[0]["memory_mb"] > 0 and targets[0]["started_at"]
    assert processes.os.getpid() not in [row["pid"] for row in rows]


def test_name_of_a_process_that_has_gone_is_empty():
    assert processes.name_of(2**31 - 1) == ""
