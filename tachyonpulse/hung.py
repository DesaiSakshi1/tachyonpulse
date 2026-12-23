"""Hung-process snapshots: when an app stops answering its health check, save what every thread and task is doing.

A frozen app cannot tell us anything itself, but Tachyon reads its memory from outside, so the dump still works.
"""

import http.client
import re
import time
from urllib.parse import urlsplit

from tachyonpulse import processes, sampler, sources, storage

CHECK_EVERY_SECONDS = 2
DEFAULT_TIMEOUT_SECONDS = 2.0
LOCAL_HOSTS = ("127.0.0.1", "localhost")

HEADER = re.compile(r"Stack dump.*?, thread (\d+) \((.*?)(?:; most recent call last)?\):$")
FRAME = re.compile(r'  File "(.*)", (?:line (\d+), )?in (.*)$')


def parse(dump: str) -> list[dict]:
    """Read Tachyon's dump as [{thread, state, frames: [{file, line, function, code, kind}]}], outermost first."""
    stacks: list[dict] = []
    for text in dump.splitlines():
        if header := HEADER.match(text):
            stacks.append({"thread": int(header[1]), "state": header[2], "frames": []})
        elif stacks and (frame := FRAME.match(text)):
            file, line, function = frame.groups()
            stacks[-1]["frames"].append(
                {"file": file, "line": int(line or 0), "function": function, "code": "", "kind": sources.kind(file)}
            )
        elif stacks and stacks[-1]["frames"] and text.strip():
            stacks[-1]["frames"][-1]["code"] = text.strip()
    return stacks


def stuck_at(threads: list[dict]) -> dict | None:
    """The line of the user's own code the main thread is in: the first place to look."""
    for thread in threads:
        if "main thread" in thread["state"]:
            return next((frame for frame in reversed(thread["frames"]) if frame["kind"] == "own"), None)
    return None


def describe(row: dict) -> dict:
    """A saved snapshot with its two dumps read into stacks."""
    threads = parse(row["threads"])
    return {**row, "threads": threads, "tasks": parse(row["tasks"]), "stuck_at": stuck_at(threads)}


def take(pid: int, reason: str) -> int:
    """Dump every thread and every asyncio task of `pid`, save both and return the snapshot id."""
    threads = sampler.dump(pid)
    try:
        tasks = sampler.dump(pid, async_aware=True)
    except sampler.SamplerError:
        tasks = ""  # not an asyncio app; the threads are still worth saving
    return storage.save_snapshot(pid, processes.name_of(pid), reason, threads, tasks)


def check_url(url: str) -> str:
    """Return `url` if it is a page on this computer, so nobody can use the server to reach other machines."""
    parts = urlsplit(url)
    if parts.scheme != "http" or parts.hostname not in LOCAL_HOSTS:
        raise ValueError(
            "The health check must be an http:// address on this computer, like http://127.0.0.1:8001/health"
        )
    parts.port  # noqa: B018  reading it raises ValueError when the port is not a number
    return url


def ping(url: str, timeout: float) -> tuple[str, float]:
    """Ask the app for one page. Returns (state, milliseconds); any HTTP answer, even an error page, is "ok"."""
    parts = urlsplit(url)
    # http.client and not urllib: it never follows a redirect to another address.
    connection = http.client.HTTPConnection(parts.hostname, parts.port, timeout=timeout)
    start = time.perf_counter()
    try:
        connection.request("GET", (parts.path or "/") + (f"?{parts.query}" if parts.query else ""))
        connection.getresponse()
        state = "ok"
    except TimeoutError:
        state = "hung"
    except OSError, http.client.HTTPException:
        state = "down"  # nothing listens there: the app has stopped or the address is wrong
    finally:
        connection.close()
    return state, round(1000 * (time.perf_counter() - start), 1)


class Watch:
    """Checks one app again and again. Each hang gives exactly one snapshot, however long it lasts."""

    def __init__(self, pid: int, url: str, timeout: float = DEFAULT_TIMEOUT_SECONDS) -> None:
        self.pid, self.url, self.timeout = pid, check_url(url), timeout
        self.armed = True

    def step(self) -> dict:
        """Do one check. Returns {state, ms, snapshot}; `snapshot` is a new snapshot's id or None."""
        state, milliseconds = ping(self.url, self.timeout)
        snapshot = None
        if state == "hung" and self.armed:
            snapshot = take(self.pid, f"No answer from {self.url} within {self.timeout:g} s")
            self.armed = False
        elif state == "ok":
            self.armed = True  # it recovered, so the next hang is a new one
        return {"state": state, "ms": milliseconds, "snapshot": snapshot}
