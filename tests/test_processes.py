"""The process picker: which Python apps are running, under names a person recognises."""

import subprocess
import time

import psutil
import pytest
from fastapi.testclient import TestClient

from tachyonpulse import processes, sampler, server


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
    # A Windows venv starts python.exe twice; only the one that runs the code can be recorded.
    # Another test run may have its own target.py, so look at this one and the process that started it.
    family = {target_pid, psutil.Process(target_pid).ppid()}
    targets = [row for row in rows if row["pid"] in family]
    assert [(row["pid"], row["name"]) for row in targets] == [(target_pid, "target.py")]
    assert targets[0]["memory_mb"] > 0 and targets[0]["started_at"]
    assert processes.os.getpid() not in [row["pid"] for row in rows]


def test_name_of_a_process_that_has_gone_is_empty():
    assert processes.name_of(2**31 - 1) == ""


def test_our_own_profiler_is_not_listed_while_it_records(target_pid, tmp_path):
    command = sampler.build_attach_command(target_pid, 3, tmp_path / "out.json", all_threads=True, fmt="gecko")
    with subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as profiler:
        time.sleep(1)
        assert profiler.poll() is None  # still recording, so it could be listed
        assert "profiling.sampling" not in [row["name"] for row in processes.list_python()]
