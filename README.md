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
| `docs/` | Design notes, weekly progress, report |
| `tests/` | Tests and overhead benchmarks |

## Week-wise plan
| Week | Profiler | Dashboard / Target app |
|---|---|---|
| 1 | PID attach CLI around `profiling.sampling` | Chaotic FastAPI target app |
| 2 | Async-aware stack walking | React flamegraph UI (static) |
| 3 | Differential analysis (commit A vs B) | Live WebSocket streaming |
| 4 | Hung-process snapshots | Search, blocker alerts, HTML reports |

## Requirements
- Python **3.15** for both TachyonPulse and the target app (Tachyon only attaches to the same minor version).
- Windows: run the terminal **as Administrator** (reading another process's memory needs debug privilege).
  Linux: root, `CAP_SYS_PTRACE` or `ptrace_scope=0`. macOS: root.

## Setup (Windows, PowerShell)
```powershell
winget install --id=astral-sh.uv -e
uv python install 3.15
uv venv --python 3.15
.venv\Scripts\activate
uv pip install pytest
```

## Quick start
```powershell
python -m tachyonpulse attach <PID> -d 10 -o stacks.txt
python -m tachyonpulse attach <PID> --async-aware
```
Output is folded stacks (`main;handler;json_loads 42`): one line per unique call stack with its sample count.

## Tests
```powershell
python -m pytest
```

Daily log: [docs/PROGRESS.md](docs/PROGRESS.md)

---
Infotact Solutions internship project — Python Development, Batch 24.1, Group 6.
