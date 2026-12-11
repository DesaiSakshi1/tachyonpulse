"""Tests for the attach wrapper. No real process is attached, so these run anywhere."""

import subprocess
import sys

import pytest

from tachyonpulse import cli


def test_build_attach_command_uses_collapsed_format():
    cmd = cli.build_attach_command(1234, 5, "out.txt")
    assert cmd[1:4] == ["-m", "profiling.sampling", "attach"]
    assert "--collapsed" in cmd
    assert cmd[cmd.index("-d") + 1] == "5"
    assert cmd[cmd.index("-o") + 1] == "out.txt"
    assert cmd[-1] == "1234"  # PID goes last
    assert "--async-aware" not in cmd


def test_build_attach_command_async_aware():
    assert "--async-aware" in cli.build_attach_command(1, 1, "o.txt", async_aware=True)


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
