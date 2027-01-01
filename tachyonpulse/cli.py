"""Command-line interface: attach, record, top, blockers, report, diff, snapshot, watch, serve."""

import argparse
import subprocess
import sys
import time
from pathlib import Path

from tachyonpulse import blocker, diff, folded, hung, report, report_html, storage
from tachyonpulse.recorder import DEFAULT_SECONDS, busy_warning, record
from tachyonpulse.sampler import SamplerError, build_attach_command

DEFAULT_PORT = 8000
SUMMARY_LIMIT = 10  # rows shown right after a recording; `top` shows more


def print_top(profile: dict, limit: int) -> None:
    print(f"{'self %':>7} {'self':>7} {'total':>7}  function")
    for row in folded.top_functions(folded.parse(profile["folded"]), limit):
        print(f"{row['self_pct']:>7} {row['self']:>7} {row['total']:>7}  {row['function']}")


def print_blockers(profile: dict) -> None:
    if not profile["blockers"]:
        stacks = folded.parse(profile["folded"])
        if profile["mode"] == "threads" and folded.loop_busy(stacks) is None:
            print("No asyncio event loop was seen, so there was nothing to block. `top` shows the busiest functions.")
            return
        print("No event-loop blockers found.")
        if folded.is_idle(stacks):
            print("The app did almost nothing during this recording. Use it while it records, and record it again.")
    for b in profile["blockers"]:
        print(f"{b['duration_ms']:>7} ms  {b['coroutine']}() blocked at {b['file']}:{b['line']}  {b['code']}")


def print_diff(before: dict, after: dict, limit: int) -> None:
    rows = diff.compare_functions(folded.parse(before["folded"]), folded.parse(after["folded"]))
    if not rows:
        print("No function changed its share of the time.")
        return
    print(f"{'before %':>8} {'after %':>8} {'change':>7}  function")
    for row in rows[:limit]:
        print(f"{row['before_pct']:>8} {row['after_pct']:>8} {row['change_pct']:>+7.1f}  {row['function']}")


def print_snapshot(snapshot_id: int) -> None:
    stuck = hung.describe(storage.get_snapshot(snapshot_id))["stuck_at"]
    where = (
        f"{stuck['function']}() at {stuck['file']}:{stuck['line']}  {stuck['code']}" if stuck else "not in your code"
    )
    print(f"Saved snapshot {snapshot_id}. Main thread: {where}")


def watch_health(watch: hung.Watch) -> None:
    """Check until Ctrl+C. Prints only changes, so a long night of healthy checks stays readable."""
    last = None
    while True:
        check = watch.step()
        if check["state"] != last:
            last = check["state"]
            print(f"{time.strftime('%H:%M:%S')}  {last}  {check['ms']} ms")
        if check["snapshot"]:
            print_snapshot(check["snapshot"])
        time.sleep(hung.CHECK_EVERY_SECONDS)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tachyonpulse", description="Profile a running Python process.")
    sub = parser.add_subparsers(dest="command", required=True)

    attach = sub.add_parser("attach", help="sample a PID and write raw folded stacks to a file")
    attach.add_argument("-o", "--output", default="stacks.txt", help="folded-stack output file")
    rec = sub.add_parser("record", help="sample a PID, find blockers and save it all in the database")
    rec.add_argument(
        "--threshold",
        type=float,
        default=blocker.DEFAULT_THRESHOLD_MS,
        help="report event-loop blocks longer than this (ms)",
    )
    rec.add_argument(
        "--exact",
        action="store_true",
        help="measure blockers inside the app with sys.monitoring (runs a small probe in it)",
    )
    rec.add_argument("--light", action="store_true", help="take a tenth of the samples, to slow the app down less")
    for command in (attach, rec):
        command.add_argument("pid", type=int, help="process ID of the target Python app")
        command.add_argument(
            "-d", "--duration", type=int, default=DEFAULT_SECONDS, help=f"seconds to sample (default {DEFAULT_SECONDS})"
        )
        command.add_argument("--async-aware", action="store_true", help="show asyncio await chains")

    top = sub.add_parser("top", help="show the busiest functions of a saved profile")
    top.add_argument("-n", "--limit", type=int, default=folded.TOP_LIMIT)
    blockers = sub.add_parser("blockers", help="show the event-loop blockers of a saved profile")
    export = sub.add_parser("report", help="write a saved profile as a PDF or HTML file")
    export.add_argument("-o", "--output", help="file name, .pdf or .html (default report-<id>.pdf)")
    for command in (top, blockers, export):
        command.add_argument("id", type=int, help="profile id printed by `record`")

    compare = sub.add_parser("diff", help="compare two saved profiles, biggest increase first")
    compare.add_argument("before", type=int, help="profile id of the old version")
    compare.add_argument("after", type=int, help="profile id of the new version")
    compare.add_argument("-n", "--limit", type=int, default=folded.TOP_LIMIT)

    snapshot = sub.add_parser("snapshot", help="save what every thread and task of a PID is doing now")
    watch = sub.add_parser("watch", help="check an app's health and save a snapshot each time it hangs")
    for command in (snapshot, watch):
        command.add_argument("pid", type=int, help="process ID of the target Python app")
    watch.add_argument("--url", required=True, help="page to ask for, like http://127.0.0.1:8001/health")
    watch.add_argument(
        "--timeout", type=float, default=hung.DEFAULT_TIMEOUT_SECONDS, help="seconds without an answer that mean hung"
    )

    serve = sub.add_parser("serve", help="start the API and dashboard")
    serve.add_argument("--host", default="127.0.0.1", help="address to listen on; change it only inside a container")
    serve.add_argument("--port", type=int, default=DEFAULT_PORT)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Parse arguments and run one command. Returns the process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "serve":
        import uvicorn  # imported here so the other commands start fast

        uvicorn.run("tachyonpulse.server:app", host=args.host, port=args.port)
        return 0

    if args.command == "diff":
        before, after = storage.get_profile(args.before), storage.get_profile(args.after)
        if before is None or after is None:
            parser.error(f"no profile with id {args.before if before is None else args.after}")
        if before["mode"] != after["mode"]:
            parser.error("both profiles must use the same mode (threads or async)")
        print_diff(before, after, args.limit)
        return 0

    if args.command in ("top", "blockers", "report"):
        profile = storage.get_profile(args.id)
        if profile is None:
            parser.error(f"no profile with id {args.id}")
        if args.command == "top":
            print_top(profile, args.limit)
        elif args.command == "report":
            output = Path(args.output or f"report-{args.id}.pdf")
            if output.suffix.lower() in (".html", ".htm"):
                output.write_text(report_html.build(profile), encoding="utf-8")
            else:
                output.write_bytes(report.build(profile))
            print(f"Wrote {output}")
        else:
            print_blockers(profile)
        return 0

    if sys.version_info < (3, 15):
        parser.error("Tachyon needs Python 3.15+ (and the target must run the same version)")
    if args.pid <= 0 or getattr(args, "duration", 1) <= 0:
        parser.error("pid and duration must be positive")

    if args.command in ("snapshot", "watch"):
        try:
            if args.command == "snapshot":
                print_snapshot(hung.take(args.pid, "Taken by hand"))
            else:
                watch_health(hung.Watch(args.pid, args.url, args.timeout))
        except (ValueError, SamplerError) as error:
            print(error, file=sys.stderr)
            return 1
        except KeyboardInterrupt:
            pass  # Ctrl+C is how a watch ends
        return 0

    if args.command == "record" and args.exact + args.async_aware + args.light > 1:
        parser.error("choose only one of --exact, --async-aware and --light")

    if args.command == "attach":
        return subprocess.run(build_attach_command(args.pid, args.duration, args.output, args.async_aware)).returncode

    try:
        mode = "async" if args.async_aware else "exact" if args.exact else "light" if args.light else "threads"
        profile_id = record(args.pid, args.duration, mode, args.threshold)
    except SamplerError as error:
        print(f"Could not record PID {args.pid}: {error}", file=sys.stderr)
        return 1
    print(f"Saved profile {profile_id}")
    profile = storage.get_profile(profile_id)
    if warning := busy_warning(profile):
        print(f"Warning: {warning}")
    print_top(profile, SUMMARY_LIMIT)
    if not args.async_aware:
        print_blockers(profile)
    return 0
