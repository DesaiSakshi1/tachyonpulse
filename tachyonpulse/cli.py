"""Command-line interface: `tachyonpulse attach <PID>`.

This is a thin wrapper around Python 3.15's built-in Tachyon profiler
(`python -m profiling.sampling`). Tachyon does the hard part (reading another
process's memory); we choose the options and the output format.
"""

import argparse
import subprocess
import sys


def build_attach_command(pid, duration, output, async_aware=False):
    """Return the Tachyon command that samples `pid` and writes folded stacks to `output`."""
    cmd = [
        sys.executable, "-m", "profiling.sampling", "attach",
        "--collapsed",            # folded stacks: "a;b;c 42" (our exchange format)
        "-d", str(duration),      # seconds to sample
        "-o", output,
    ]
    if async_aware:
        cmd.append("--async-aware")  # rebuild stacks across `await` boundaries
    cmd.append(str(pid))
    return cmd


def main(argv=None):
    """Parse arguments and run Tachyon. Returns the process exit code."""
    parser = argparse.ArgumentParser(prog="tachyonpulse", description="Profile a running Python process.")
    sub = parser.add_subparsers(dest="command", required=True)

    attach = sub.add_parser("attach", help="sample a running Python process by PID")
    attach.add_argument("pid", type=int, help="process ID of the target Python app")
    attach.add_argument("-d", "--duration", type=int, default=10, help="seconds to sample (default 10)")
    attach.add_argument("-o", "--output", default="stacks.txt", help="folded-stack output file")
    attach.add_argument("--async-aware", action="store_true", help="show asyncio await chains")

    args = parser.parse_args(argv)

    if sys.version_info < (3, 15):
        parser.error("Tachyon needs Python 3.15+ (and the target must run the same version)")
    if args.pid <= 0 or args.duration <= 0:
        parser.error("pid and duration must be positive")

    cmd = build_attach_command(args.pid, args.duration, args.output, args.async_aware)
    print("Running:", " ".join(cmd))
    return subprocess.run(cmd).returncode
