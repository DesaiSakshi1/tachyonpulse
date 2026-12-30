"""Overhead benchmark: requests per second with and without TachyonPulse attached.

Run:  python -m benchmarks.overhead [blocks] [rates...]   (plug the laptop in and close other programs)

It starts the target app, keeps it fully busy with /health requests (the
cheapest endpoint, so any slowdown is easy to see) and measures in blocks.
Every block has one round of each kind, in a new order each time, so slow
drifts (heat, other programs) hit all of them equally:

  baseline   no profiler
  control    no profiler again: shows how big plain noise is
  N Hz       profiler attached, taking N samples per second
  Nb Hz      the same, saved in Tachyon's compact binary format
  Nm Hz      N samples per second of the main thread only

Each rate is compared with the average of the two rounds without a profiler, so one lucky round counts less.
A rate passes the 2% goal only if its mean drop plus two standard errors is below 2%.
"""

import asyncio
import random
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from tachyonpulse.sampler import build_attach_command

BLOCKS = 12  # more blocks give a smaller error
RATES = ("1000", "200")  # 1000 is the default of `tachyonpulse record`
SECONDS = 5
WARMUP = 1.5  # time for Tachyon to attach before we start counting
CONNECTIONS = 32
REQUEST = b"GET /health HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n"


async def client(deadline):
    """Send requests one after another on one connection. Returns how many were answered."""
    reader, writer = await asyncio.open_connection("127.0.0.1", 8001)
    done = 0
    while time.perf_counter() < deadline:
        writer.write(REQUEST)
        head = await reader.readuntil(b"\r\n\r\n")
        if not head.startswith(b"HTTP/1.1 200"):
            raise RuntimeError(f"unexpected answer: {head[:60]!r}")
        length = int(head.lower().split(b"content-length: ")[1].split(b"\r\n")[0])
        await reader.readexactly(length)
        done += 1
    writer.close()
    return done


async def throughput():
    """Return (requests per second, share of one CPU core used by this load generator)."""
    start, cpu = time.perf_counter(), time.process_time()
    counts = await asyncio.gather(*(client(start + SECONDS) for _ in range(CONNECTIONS)))
    elapsed = time.perf_counter() - start
    return sum(counts) / elapsed, (time.process_time() - cpu) / elapsed


def measure(pid, rate, folder):
    """Measure one round. `rate` is samples per second ("100", "100b" for binary or "100m" for the main
    thread only), or None."""
    profiler = None
    if rate:
        # The same options `tachyonpulse record` uses, running for the whole round.
        options = build_attach_command(
            pid,
            SECONDS + 3,
            Path(folder) / "out",
            all_threads=not rate.endswith("m"),
            fmt="binary" if rate.endswith("b") else "gecko",
            rate=int(rate.rstrip("bm")),
        )
        profiler = subprocess.Popen(options, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(WARMUP)
    if profiler and profiler.poll() is not None:
        raise RuntimeError("the profiler stopped before the measurement")
    result = asyncio.run(throughput())
    if profiler and profiler.wait() != 0:
        raise RuntimeError("the profiler failed during the measurement")
    return result


def main(blocks, rates):
    target = subprocess.Popen([sys.executable, "-m", "target_app.app"], stdout=subprocess.PIPE, text=True)
    try:
        pid = int(target.stdout.readline().split(":")[1])
        time.sleep(3)
        rounds = {"baseline": None, "control": None, **{f"{rate} Hz": rate for rate in rates}}
        drops, load_cpu = {name: [] for name in rounds if name != "baseline"}, []
        with tempfile.TemporaryDirectory() as folder:
            measure(pid, None, folder)  # first round only warms everything up
            for block in range(blocks):
                speed = {}
                for name in random.sample(list(rounds), len(rounds)):
                    speed[name], cpu = measure(pid, rounds[name], folder)
                    load_cpu.append(cpu)
                for name, values in drops.items():
                    plain = speed["baseline"] if name == "control" else (speed["baseline"] + speed["control"]) / 2
                    values.append(100 * (plain - speed[name]) / plain)
                print(
                    f"block {block + 1:>2}: " + ", ".join(f"{n} {speed[n]:.0f}" for n in rounds) + " req/s", flush=True
                )

        print("\nDrop in requests per second compared with no profiler:")
        for name, values in drops.items():
            error = statistics.stdev(values) / len(values) ** 0.5
            mean, median = statistics.mean(values), statistics.median(values)
            print(f"  {name:>8}: mean {mean:+.2f}% (+/- {error:.2f}), median {median:+.2f}%")
        print(f"Load generator CPU: {100 * statistics.mean(load_cpu):.0f}% of one core (must stay below 100%)")
    finally:
        target.kill()


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else BLOCKS, sys.argv[2:] or RATES)
