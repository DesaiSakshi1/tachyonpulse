"""Find the Python apps running on this computer, so nobody has to look up a PID by hand."""

import os
import re
from datetime import UTC, datetime
from pathlib import PureWindowsPath

import psutil

OPTIONS_WITH_VALUE = {"-X", "-W"}  # interpreter options followed by a separate value
SERVERS = {"uvicorn", "gunicorn", "hypercorn"}  # they run an app given as "module:variable"
PROFILER = "profiling.sampling"  # what sampler.py starts for every recording


def label(cmdline: list[str]) -> str:
    """Name a program by its module or script. Arguments are left out: they can contain passwords."""
    name = _program(cmdline)
    if name.removesuffix(".exe") in SERVERS:  # "uvicorn" says nothing, "shop.main:app" does
        return next((argument for argument in cmdline if re.fullmatch(r"[\w.]+:\w+", argument)), name)
    return name


def _program(cmdline: list[str]) -> str:
    arguments = iter(cmdline[1:])
    for argument in arguments:
        if argument == "-m":
            return next(arguments, "python")
        if argument == "-c":
            return "python -c"
        if argument in OPTIONS_WITH_VALUE:
            next(arguments, None)
        elif not argument.startswith("-"):
            return PureWindowsPath(argument).name  # understands both \ and / separators
    return "python"


def name_of(pid: int) -> str:
    """Return the program name of `pid`, or "" when it has gone or may not be read."""
    try:
        return label(psutil.Process(pid).cmdline())
    except psutil.Error, OverflowError:
        return ""


def _port(process: psutil.Process) -> int | None:
    """The port the app listens on, or None. It is where a health check can reach it."""
    try:
        listening = [c.laddr.port for c in process.net_connections("tcp") if c.status == psutil.CONN_LISTEN]
    except psutil.Error:
        return None
    return min(listening, default=None)


def list_python() -> list[dict]:
    """Return the running Python programs, newest first, without TachyonPulse itself."""
    found = {}
    # Only the name is read for every process. The rest is slow on Windows, so it is read for Python only.
    for process in psutil.process_iter(["name"]):
        if not (process.info["name"] or "").lower().startswith("python"):
            continue
        try:
            info = process.as_dict(["ppid", "cmdline", "create_time", "memory_info"])
        except psutil.NoSuchProcess:
            continue
        if info["cmdline"] and info["memory_info"]:
            found[process.pid] = info | {"port": _port(process)}
    # On Windows a venv's python.exe only starts the real Python as a child with the same arguments.
    launchers = {
        info["ppid"]
        for info in found.values()
        if info["ppid"] in found and found[info["ppid"]]["cmdline"][1:] == info["cmdline"][1:]
    }
    return [
        {
            "pid": pid,
            "name": label(info["cmdline"]),
            "started_at": datetime.fromtimestamp(info["create_time"], UTC).isoformat(timespec="seconds"),
            "port": info["port"],
            "memory_mb": round(info["memory_info"].rss / 1_000_000, 1),
        }
        for pid, info in sorted(found.items(), key=lambda item: -item[1]["create_time"])
        if pid not in launchers and pid != os.getpid() and label(info["cmdline"]) != PROFILER
    ]
