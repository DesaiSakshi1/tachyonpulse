# TachyonPulse: Final Project Report

**Name:** Sakshi Santosh Desai

**Internship:** Infotact Solutions, Python Development, Batch 24.1, Group 6 (10 Dec 2026 to 10 Jan 2027)

**Project:** Project 2, TachyonPulse, a production async and thread profiler for Python 3.15

**Source code:** github.com/DesaiSakshi1/tachyonpulse

**Report date:** 26 Dec 2026

## Summary

TachyonPulse finds the line of code that makes a running Python web app slow. It attaches to the app by its process ID.
The app is not restarted and its code is not changed.

- It found a hidden 50 ms `time.sleep()` inside an `async def` route, with the right file and line number.
- It compares two recordings, shows a live view every 2 seconds, and saves a snapshot when an app freezes.
- It has a command line tool, a REST and WebSocket API, a SQLite database and a React dashboard.
- 114 Python tests and 16 dashboard tests run on every push. It is tested on Windows 11, and on Linux with Docker.

**One goal is only partly met.** The app should lose less than 2% of its speed. The light mode does this on Windows (0.5%), but
not on Linux (2.4%). The normal mode costs a fully busy app about 10%.

## 1. The problem

An `asyncio` app runs many requests on one thread, called the event loop. If one request does slow work without `await`,
every other user waits. The team sees a slow app but not the reason.

Older profilers such as `cProfile` follow every function call. That slows the app down, and the app usually has to be
restarted or changed. During a real problem in production, both are difficult.

**Goal:** point a tool at a running process and see the exact line that blocks the event loop.

## 2. Requirements and results

| Requirement | Result |
|---|---|
| Attach to a running process, no code changes | Done |
| Demo app with a memory leak, CPU spikes and blockers | Done |
| Async-aware view with full await chains | Done |
| Flame graph dashboard with React and D3 | Done |
| Find blocks over a limit the user can choose | Done |
| Find the hidden 50 ms `time.sleep()` | Passed |
| Slow the app down by less than 2% | Partly met: Windows light mode only |
| Compare two recordings | Done |
| Live view every 2 seconds over WebSockets | Done |
| Snapshot when the health check fails | Done |
| Search, blocker alerts, HTML report | Done |
| Database | Done |
| Deployment with Docker | Done |

The project document also names Rust for the part that builds the flame graph. I wrote it in Python only.

## 3. How it works

1. The user picks a running app in the dashboard, or gives its process ID on the command line.
2. `sampler.py` starts Tachyon, the sampling profiler that is new in Python 3.15 (PEP 799). It reads the app's memory from
outside, about 1000 times a second, and notes which function every thread is in.
3. `blocker.py` looks at the samples in time order. If the event loop is inside the same coroutine for longer than the limit
(20 ms by default), that is a block.
4. `folded.py` counts equal call stacks and builds the tree for the flame graph.
5. `storage.py` saves the result in SQLite.
6. `server.py` (FastAPI) sends it to the React dashboard.

| Layer | Technology | Main files |
|---|---|---|
| Profiler | Python 3.15 `profiling.sampling`, `sys.monitoring`, `sys.remote_exec` | `sampler.py`, `blocker.py`, `exact.py`, `hung.py` |
| Backend | FastAPI, WebSockets | `server.py`, `live.py`, `recorder.py` |
| Database | SQLite with foreign keys and an index | `storage.py` |
| Frontend | React 19, d3-flame-graph, Vite | `dashboard/src/` |
| Demo app | FastAPI app with bugs planted on purpose | `target_app/app.py` |
| Delivery | Docker Compose, GitHub Actions | `compose.yaml`, `.github/workflows/` |

## 4. Main features

### Find the blocking line

The page starts with the answer in one sentence. Below it are a timeline of every block, a flame graph, and the blocking
lines with the worst first.

![A recording of the demo app: the finding, the timeline, the flame graph and the blocking lines](images/blockers.jpg)

### See who waits for whom

The async view shows the full chain of `await` calls for each task.

![The async view with a full await chain](images/async-flamegraph.jpg)

### Compare two recordings

Two recordings rarely have the same length, so shares of time are compared, not seconds. Green takes less time than before,
red takes more.

![Two recordings compared: the blocking function takes less time in the second one](images/compare.jpg)

### Watch live

A new flame graph arrives over a WebSocket every 2 seconds. The user can pause on any moment.

![The live view of the demo app](images/live.jpg)

### Catch a complete freeze

TachyonPulse calls the app's health page every 2 seconds. If there is no answer in time, it saves where every thread and task
is. This works on a frozen app, because its memory is read from outside.

![A snapshot of a frozen app: the main thread waits for a lock in hang() at app.py line 92](images/freeze.jpg)

### Two ways to find blocks

| | From samples (default) | Exact (optional) |
|---|---|---|
| How | Reads the app from outside | Runs a small `sys.monitoring` probe inside the app, then removes it |
| Measured for a 50 ms sleep | 33.9 to 63.3 ms | 50.1 to 51.1 ms |
| Best for | A live production app | Exact numbers |

## 5. Important design decisions

- **Sampling, not tracing.** Taking a sample from outside costs far less than following every call.
- **Two separate views.** Tachyon cannot record all threads and async chains together, so the user picks a view.
- **Timestamps are kept.** Simple stack counts cannot say how long one block was. The Gecko format keeps the time of each
sample.
- **Only this computer.** The server can look inside other processes, so it listens on 127.0.0.1, refuses other host names and
checks the origin of WebSockets.
- **Snapshots from outside.** A frozen app cannot run code, so a probe inside it would wait forever.

## 6. Testing

| Check | Result |
|---|---|
| Python tests (`pytest`) | 114 passed, about 95% of the code covered |
| Dashboard tests (`node --test`) | 16 passed |
| Style (`ruff`, `oxlint`) | No problems found |
| Browser check in Chrome | Done at desktop and phone size |
| Docker on Linux | GitHub builds both containers, records the demo app and takes a snapshot |

GitHub Actions runs the automatic checks on every push. Some tests start a real Python process and attach to it, so they test
the real profiler and not a copy of its output. One of them repeats the main check: the hidden 50 ms sleep must be found.

### Speed test

The demo app was kept fully busy, which is the worst case. Six machines at GitHub compared its requests per second with and
without the profiler. A rate passes only if its average loss plus two standard errors is below 2%.

| | Windows | Linux |
|---|---|---|
| No profiler, measured twice (noise) | -0.7% ± 0.8 | -0.7% ± 0.7 |
| Light mode, 100 samples a second | +0.5% ± 0.7 | +2.4% ± 0.8 |
| Normal mode, 1000 samples a second | +9.0% ± 1.5 | +10.6% ± 0.8 |

Light mode still found all 20 of 20 hidden 50 ms sleeps. It can miss blocks shorter than 40 ms. The normal mode was measured in a
separate run. Full numbers are in `docs/BENCHMARKS.md`.

## 7. Problems I met and what I learned

| Problem | What I did | What I learned |
|---|---|---|
| Stack counts did not show how long a block was | Changed to a format with timestamps | Check what the data can answer before building on it |
| The first speed test was not clear | Added a control round with no profiler | A result means nothing until the noise is known |
| Listing the running apps used about 1 s of CPU | Measured it and read less data: about 0.01 s | A profiler must be light too |
| Recording at 1000 samples a second slowed a fully busy app by about 10% | Measured lower rates and added a light mode | Measure the cost of a tool, never assume it |
| Two requests upgraded the database at the same time | Took a lock first, and added a test | Some errors appear only with two users |
| A test failed when the laptop was on battery | Removed its dependence on the laptop's speed | Tests must not depend on the machine |

## 8. Limits

- TachyonPulse and the app must use the same Python version, 3.15.
- It needs permission to read the other process. On Linux and macOS that is usually root.
- Two blocks of the same function less than 1 ms apart are counted as one.
- It supports the standard asyncio event loop, not uvloop.
- Normal mode slows a fully busy app by about 10%. Light mode is meant for live apps.
- It was tested on the demo app, not yet on a large production system.

## 9. Next steps

- Bring light mode under 2% on Linux too, and repeat the Windows test.
- Try it on other real open source apps.
- Support uvloop.
- Send an alert, for example by email, when a freeze is caught.

## 10. Tools and sources

- Python 3.15 documentation: `profiling.sampling`, `sys.monitoring`, `sys.remote_exec`; PEP 799, PEP 768 and PEP 669.
- FastAPI, SQLite, React, Vite, d3-flame-graph, pytest, Ruff, Docker, GitHub Actions.
- Claude Code, an AI coding assistant, helped with code, tests and documents. The commit history shows this.
