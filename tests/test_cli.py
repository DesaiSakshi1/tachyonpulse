"""Tests for the attach wrapper. No real process is attached, so these run anywhere."""

import subprocess
import sys

import pytest

from tachyonpulse import cli, storage
from tachyonpulse.sampler import build_attach_command


def test_build_attach_command_uses_collapsed_format():
    cmd = build_attach_command(1234, 5, "out.txt")
    assert cmd[1:4] == ["-m", "profiling.sampling", "attach"]
    assert "--collapsed" in cmd
    assert cmd[cmd.index("-d") + 1] == "5"
    assert cmd[cmd.index("-o") + 1] == "out.txt"
    assert cmd[-1] == "1234"  # PID goes last
    assert "--async-aware" not in cmd


def test_build_attach_command_async_aware():
    assert "--async-aware" in build_attach_command(1, 1, "o.txt", async_aware=True)


def test_main_runs_tachyon(monkeypatch):
    calls = []
    monkeypatch.setattr(sys, "version_info", (3, 15, 0))
    monkeypatch.setattr(subprocess, "run", lambda cmd: calls.append(cmd) or subprocess.CompletedProcess(cmd, 0))
    assert cli.main(["attach", "42", "-d", "3"]) == 0
    assert calls[0][-1] == "42"


@pytest.mark.parametrize("argv", [["attach", "0"], ["attach", "5", "-d", "-1"]])
def test_main_rejects_bad_numbers(monkeypatch, argv):
    monkeypatch.setattr(sys, "version_info", (3, 15, 0))
    with pytest.raises(SystemExit):
        cli.main(argv)


def test_main_rejects_old_python(monkeypatch):
    monkeypatch.setattr(sys, "version_info", (3, 14, 0))
    with pytest.raises(SystemExit):
        cli.main(["attach", "42"])


def test_record_reports_missing_process(monkeypatch, capsys):
    def fail(*_args):
        raise cli.SamplerError("process does not exist")

    monkeypatch.setattr(cli, "record", fail)
    assert cli.main(["record", "42"]) == 1
    assert "process does not exist" in capsys.readouterr().err


def test_top_prints_saved_profile(capsys):
    profile_id = storage.save_profile(42, 5, "threads", "tid:1;app.py:main:3;app.py:slow:9 10")
    assert cli.main(["top", str(profile_id)]) == 0
    assert "app.py:slow" in capsys.readouterr().out


def test_blockers_says_when_the_app_was_not_used(capsys):
    loop = "tid:1;base_events.py:BaseEventLoop.run_forever:600"
    profile_id = storage.save_profile(42, 5, "threads", f"{loop};selectors.py:EpollSelector.select:4 900")
    assert cli.main(["blockers", str(profile_id)]) == 0
    assert "almost nothing" in capsys.readouterr().out


def test_blockers_says_when_the_app_has_no_event_loop(capsys):
    profile_id = storage.save_profile(42, 5, "threads", "tid:1;socketserver.py:BaseServer.serve_forever:235 90")
    assert cli.main(["blockers", str(profile_id)]) == 0
    assert "No asyncio event loop" in capsys.readouterr().out


def test_serve_listens_only_on_this_computer_unless_told_otherwise():
    assert cli.build_parser().parse_args(["serve"]).host == "127.0.0.1"
    assert cli.build_parser().parse_args(["serve", "--host", "0.0.0.0"]).host == "0.0.0.0"
