# TachyonPulse

**Zero-Overhead Production Async & Thread Profiler** for Python 3.15.

TachyonPulse attaches to a *running* Python process by its PID — no code changes, no restart —
and shows where time is spent across OS threads and `asyncio` tasks. It is built on Python 3.15's
new Tachyon sampling profiler (`profiling.sampling`, PEP 799).

## Goals
- Attach to a live process by PID and capture thread + async task stacks
- Detect coroutines that block the event loop longer than a threshold (e.g. 20 ms)
- Build folded-stack flamegraphs and diff two profiles to find regressions
- Stream live flamegraphs to a React + d3-flame-graph dashboard over WebSockets
- Keep overhead on the target app under 2%

## Project structure
| Folder | Purpose |
|---|---|
| `tachyonpulse/` | Profiler package: PID attach, async-aware sampling, blocker detection, diffing |
| `target_app/` | FastAPI + asyncio demo app with deliberate slow spots to profile |
| `dashboard/` | React + d3-flame-graph live APM dashboard |
| `site/` | One-page website about the project. `.github/workflows/pages.yml` puts it online with GitHub Pages |
| `docs/` | Design notes, weekly progress, report |
| `tests/` | Tests and overhead benchmarks |

## Week-wise plan
| Week | Profiler | Dashboard / Target app |
|---|---|---|
| 1 | PID attach CLI around `profiling.sampling` | Chaotic FastAPI target app |
| 2 | Async-aware stack walking | React flamegraph UI (static) |
| 3 | Differential analysis (commit A vs B) | Live WebSocket streaming |
| 4 | Hung-process snapshots | Search, blocker alerts, HTML and PDF reports |

## Status
All features of the four-week plan are built: sampler, async view, blocker detection (from samples, or exact with
`sys.monitoring`), comparing recordings, live streaming, hung-app snapshots, search, blocker alerts, and HTML and PDF reports.
The 50 ms detection check passes. The "below 2% overhead" goal is met on Windows in light mode (0.5%), but not on Linux
(2.4%). Normal mode costs a fully busy app about 10%, see
[docs/BENCHMARKS.md](docs/BENCHMARKS.md).

![A recording: the finding, the timeline of event-loop blocks, the flamegraph and the blocking lines](docs/images/blockers.jpg)
![Async view with the full await chain](docs/images/async-flamegraph.jpg)

GitHub Actions runs the same checks and all tests on every push ([.github/workflows/ci.yml](.github/workflows/ci.yml)).

## Requirements
- Python **3.15** for both TachyonPulse and the target app (Tachyon only attaches to the same minor version).
- Node.js, to build the dashboard.
- Permission to read the target. On Windows, attaching to an app started by the same user worked from a normal
  terminal; for other apps use an Administrator terminal. Linux: root, `CAP_SYS_PTRACE` or `ptrace_scope=0`. macOS: root.

## Setup (Windows, PowerShell)
```powershell
winget install --id=astral-sh.uv -e
uv python install 3.15
uv venv --python 3.15
.venv\Scripts\activate
uv pip install -e ".[dev]"
cd dashboard
npm install
npm run build
cd ..
```

## Try it
```powershell
python -m target_app.app            # terminal 1: demo app with deliberate bugs, prints its PID
python -m tachyonpulse serve        # terminal 2: open http://localhost:8000 and enter the PID
```
Call `http://127.0.0.1:8001/blocking` a few times while recording, so there is something to find.
`/hang` freezes the demo app for 15 seconds, to try the health watch.

Without the dashboard:
```powershell
python -m tachyonpulse record <PID> -d 10          # record, analyse and save
python -m tachyonpulse record <PID> --async-aware  # show await chains
python -m tachyonpulse top <PROFILE_ID>            # busiest functions
python -m tachyonpulse blockers <PROFILE_ID>       # event-loop blockers
python -m tachyonpulse diff <OLD_ID> <NEW_ID>      # what changed between two recordings
python -m tachyonpulse record <PID> --light        # a tenth of the samples: slows a live app down less
python -m tachyonpulse record <PID> --exact        # exact block times: runs a small probe inside the app
python -m tachyonpulse report <PROFILE_ID> -o report.pdf   # an A4 report to print or send
python -m tachyonpulse report <PROFILE_ID> -o report.html  # the same recording as one web page
python -m tachyonpulse snapshot <PID>              # where is every thread and task right now
python -m tachyonpulse watch <PID> --url http://127.0.0.1:8001/health  # snapshot when the app freezes
# Live view: in the dashboard, pick an app and press Watch live (updates every 2 s)
python -m tachyonpulse attach <PID> -o stacks.txt  # raw folded stacks in a file
```

## Try it with Docker
```powershell
docker compose up --build           # then open http://localhost:8000
```
This starts the demo app and the profiler in two Linux containers. The demo app has PID 1.

## Tests and benchmark
```powershell
python -m pytest
python -m ruff check .           # PEP 8 style and common bugs
python -m ruff format --check .  # same layout everywhere
python -m benchmarks.overhead
python -m benchmarks.busy_computer PID  # needs target_app running
```

Product report: [PDF](docs/TachyonPulse_Product_Report.pdf) or [Markdown](docs/PRODUCT_REPORT.md).
Slides: [docs/TachyonPulse_Slides.pptx](docs/TachyonPulse_Slides.pptx)

Design: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). Daily log: [docs/PROGRESS.md](docs/PROGRESS.md)

