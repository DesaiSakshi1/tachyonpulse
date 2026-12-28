"""Do other programs make the target look slower than it is?  python -m benchmarks.busy_computer PID

Records target_app (it must listen on port 8001) while 0 to all processor threads are kept busy by other programs.
"""

import statistics
import subprocess
import sys
import threading
import urllib.request

import psutil

from tachyonpulse import recorder

APP = "http://127.0.0.1:8001"
ROUTES = ("/cpu", "/json-heavy", "/blocking")
SECONDS = 3
ROUNDS = 2


def _requests(stop: threading.Event) -> None:
    while not stop.wait(0.1):
        for route in ROUTES:
            urllib.request.urlopen(APP + route, timeout=30).read()


def measure(pid: int, others: int) -> tuple[float, dict[str, list[float]]]:
    """Return how busy the computer was (%), and the length of every block by coroutine."""
    programs = [subprocess.Popen([sys.executable, "-c", "while True: pass"]) for _ in range(others)]
    stop = threading.Event()
    visitor = threading.Thread(target=_requests, args=(stop,))
    visitor.start()
    try:
        found = recorder.capture(pid, SECONDS, threshold_ms=5)
    finally:
        stop.set()
        visitor.join()
        for program in programs:
            program.kill()
            program.wait()
    lengths: dict[str, list[float]] = {}
    for block in found.blockers:
        lengths.setdefault(block["coroutine"], []).append(block["duration_ms"])
    return found.computer_busy, lengths


def main() -> None:
    pid, threads = int(sys.argv[1]), psutil.cpu_count()
    names = ("cpu", "json_heavy", "blocking")
    print("others  busy  " + "  ".join(f"{name:>18}" for name in names) + "  (median / longest ms)")
    for _ in range(ROUNDS):
        for others in sorted({0, threads // 4, threads // 2, threads * 3 // 4, threads}):
            busy, lengths = measure(pid, others)
            cells = [lengths.get(name, [0]) for name in names]
            text = "  ".join(f"{statistics.median(cell):>9.1f}/{max(cell):>8.1f}" for cell in cells)
            print(f"{others:>6}  {busy:>3.0f}%  {text}", flush=True)


if __name__ == "__main__":
    main()
