"""Week 1: thin CLI wrapper around Python 3.15's Tachyon sampler (profiling.sampling)."""
import argparse
import subprocess
import sys


def build_command(pid: int, duration: int, flamegraph: str | None) -> list[str]:
    cmd = [sys.executable, "-m", "profiling.sampling", "attach", str(pid), "-d", str(duration)]
    if flamegraph:
        cmd += ["--flamegraph", "-o", flamegraph]
    return cmd


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tachyonpulse")
    sub = parser.add_subparsers(dest="command", required=True)
    attach = sub.add_parser("attach", help="Profile a running Python process by PID")
    attach.add_argument("pid", type=int)
    attach.add_argument("-d", "--duration", type=int, default=10, help="seconds to sample")
    attach.add_argument("--flamegraph", metavar="FILE", help="write an HTML flamegraph")
    args = parser.parse_args(argv)
    return subprocess.call(build_command(args.pid, args.duration, args.flamegraph))
