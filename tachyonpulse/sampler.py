"""Sampler engine: runs Tachyon against a PID and returns what it recorded."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple

import psutil

SAMPLE_RATE_HZ = 1000  # one sample every millisecond
LIGHT_RATE_HZ = 100  # costs the app less, but blocks under 40 ms can be missed (docs/BENCHMARKS.md)
DUMP_TRIES = 3  # the target keeps running while it is read, so one read can meet a half-changed stack


class Frame(NamedTuple):
    file: str
    func: str
    line: int


# {thread_id: [(time_ms, (outermost Frame, ..., innermost Frame)), ...]}
type Timeline = dict[int, list[tuple[float, tuple[Frame, ...]]]]


class SamplerError(RuntimeError):
    """Tachyon could not record the target process."""


def _failure(pid: int, output: str, otherwise: str) -> SamplerError:
    """Why Tachyon failed, in words the user can act on. An old PID from the recordings list is the usual reason."""
    if not psutil.pid_exists(pid):
        return SamplerError(
            f"No program with PID {pid} is running now. A program gets a new PID each time it starts, so an old "
            "recording shows an old PID. Choose the app from the list of running apps."
        )
    details = output.strip().splitlines()
    return SamplerError(details[-1] if details else otherwise)


def build_attach_command(
    pid: int,
    duration: int,
    output: str | Path,
    async_aware: bool = False,
    all_threads: bool = False,
    fmt: str = "collapsed",
    rate: int = SAMPLE_RATE_HZ,
) -> list[str]:
    """Return the Tachyon command that samples `pid` and writes `fmt` output to `output`."""
    cmd = [
        sys.executable,
        "-m",
        "profiling.sampling",
        "attach",
        f"--{fmt}",
        "-r",
        str(rate),  # samples per second
        "-d",
        str(duration),
        "-o",
        str(output),
    ]
    if async_aware:
        cmd.append("--async-aware")  # rebuild stacks across `await` boundaries
    if all_threads:
        cmd.append("--all-threads")  # Tachyon does not allow this together with --async-aware
    cmd.append(str(pid))
    return cmd


def _record(pid: int, duration: int, **options) -> str:
    """Run Tachyon into a temporary file and return the file's text."""
    with tempfile.TemporaryDirectory() as folder:
        output = Path(folder) / "profile.out"
        cmd = build_attach_command(pid, duration, output, **options)
        result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if result.returncode != 0 or not output.exists():
            raise _failure(pid, result.stderr or result.stdout, f"no samples recorded from PID {pid}")
        return output.read_text(encoding="utf-8")


def dump(pid: int, async_aware: bool = False) -> str:
    """Return the stacks of every thread (or of every asyncio task) at this moment, as Tachyon's text."""
    which = ["--async-aware", "--async-mode", "all"] if async_aware else ["--all-threads"]
    cmd = [sys.executable, "-m", "profiling.sampling", "dump", *which, str(pid)]
    for _ in range(DUMP_TRIES):
        result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout
    raise _failure(pid, result.stderr, f"no stacks found in PID {pid}")


def record_async(pid: int, duration: int) -> str:
    """Record asyncio tasks with their await chains. Returns folded stacks."""
    return _record(pid, duration, async_aware=True)


def record_threads(pid: int, duration: int, rate: int = SAMPLE_RATE_HZ) -> Timeline:
    """Record every thread with timestamps. Returns a timeline (see read_timeline)."""
    return read_timeline(json.loads(_record(pid, duration, all_threads=True, fmt="gecko", rate=rate)))


def read_timeline(gecko: dict) -> Timeline:
    """Turn Tachyon's Gecko JSON into {thread_id: [(time_ms, (Frame, ...)), ...]}, outermost frame first."""
    strings = gecko["shared"]["stringArray"]
    timeline = {}
    for thread in gecko["threads"]:
        stacks, frames, funcs = thread["stackTable"], thread["frameTable"], thread["funcTable"]
        full = []  # full[i] = all frames of stack i; a parent always comes before its children
        for frame, prefix in zip(stacks["frame"], stacks["prefix"], strict=True):
            func = frames["func"][frame]
            file = funcs["fileName"][func]
            here = Frame(
                "" if file is None else strings[file], strings[funcs["name"][func]], frames["line"][frame] or 0
            )
            full.append((full[prefix] if prefix is not None else ()) + (here,))
        samples = thread["samples"]
        timeline[thread["tid"]] = [
            (time, full[stack])
            for time, stack in zip(samples["time"], samples["stack"], strict=True)
            if stack is not None
        ]
    return timeline
