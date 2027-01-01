# TachyonPulse: Product Report

**Subtitle:** Performance diagnosis for live Python apps

**Issue:** Version 0.1, December 2026

**Built for:** Engineering and operations teams

**Runs on:** Windows 11, Linux and Docker

**Requires:** Python 3.15

## Executive summary

TachyonPulse shows which line of code makes a running web application slow.

| 20 of 20 | 0 | 172 | 0.5% |
|---|---|---|---|
| hidden 50 ms stalls found in testing | restarts or code changes needed | automatic tests on every change | slowdown in light mode on Windows (2.4% on Linux) |

It connects to a running Python application from outside, records it for a few seconds and names the file, the line and the time
lost. The application keeps serving its users while this happens.

- **For managers:** a printed report with a summary, priorities and an action plan.
- **For developers:** the exact line with its source code, a flame graph and a comparison of before and after.
- **For operations:** a live view, and an automatic snapshot when an application stops answering.

**One target is only partly met.** Recording should cost the application less than 2% of its speed. Light mode reaches this on
Windows, but not yet on Linux. Chapter "Quality and performance" has all the numbers.

### The problem it solves

Modern Python web applications serve many users on one thread, called the event loop. This is fast as long as every piece of code
gives way while it waits. If one request does slow work without giving way, every other user waits too. The team sees a slow
application, but not the reason, and usual tools do not show it.

| | Classic profiler | TachyonPulse |
|---|---|---|
| Start | Application is often restarted or changed | Connects to the running application |
| Method | Follows every function call | Takes samples from outside |
| Answer | A list of functions | The line that blocked all users, and for how long |
| Frozen application | Cannot run inside it | Still reads where every thread is stuck |

## What it does

Six tools in one dashboard, from the first suspicion to the proof that a fix worked.

### Find the blocking line

The page starts with the answer in one sentence. Below it are every block over time, a flame graph, and the blocking lines with the
worst first. The blocks can be shown as points or as a bar graph, and on the full screen for a meeting.

![A recording: the result, every block over time, the flame graph and the blocking lines](images/blockers.jpg)

### Hand over a printed report

Every recording can be downloaded as an A4 report, designed for black and white office printers. It has a summary for managers, findings with priority, evidence and advice for
developers, and an action plan with room for owners, dates and signatures.

![Three pages of a report: the cover, the summary for managers, and the findings](images/report.jpg)

### See who waits for whom

The async view follows every task along its full chain of waiting calls.

![The async view with a full chain of calls](images/async-flamegraph.jpg)

### Prove that a fix worked

Two recordings are compared by their share of the time, so their length does not matter. The table on the
right shows the change for each function.

![Two recordings compared: the JSON function takes less time in the second one](images/compare.jpg)

### Watch live

A new picture arrives every 2 seconds. It can be paused at any moment.

![The live view](images/live.jpg)

### Catch a complete freeze

TachyonPulse calls the application's health page every 2 seconds. If no answer comes in time, it saves where every thread and task
is stuck. This works on a frozen application, because its memory is read from outside.

![A snapshot of a frozen application: the main thread waits for a lock](images/freeze.jpg)

## How it works

It reads the application from outside.

1. The user picks a running application in the dashboard, or gives its process ID on the command line.
2. The sampler starts Tachyon, the sampling profiler that is new in Python 3.15. It looks about 1000 times a second at which
function every thread is in.
3. The detector goes through the samples in time order. If the event loop stays in one piece of code longer than the limit (20 ms
by default), that is a block.
4. The result is saved in a local database and shown in the dashboard.

| Layer | Technology |
|---|---|
| Measuring | Python 3.15 `profiling.sampling`, `sys.monitoring` and `sys.remote_exec` |
| Server | FastAPI with a REST and a WebSocket interface |
| Storage | SQLite with foreign keys and an index |
| Dashboard | React 19 and d3-flame-graph, in a light and a dark theme |
| Reports | A4 PDF (ReportLab) and a single HTML file, both in black and white |
| Delivery | Docker Compose, with automatic checks on GitHub Actions |

### Two ways to measure a block

| | From samples (default) | Exact (optional) |
|---|---|---|
| Method | Reads the application from outside | Runs a small probe inside it, then removes it |
| Measured for a 50 ms stall | 33.9 to 63.3 ms | 50.1 to 51.1 ms |
| Best for | A live production application | Exact numbers |

### Security

- The server can look inside other processes, so it answers only on the same computer by default.
- It refuses unknown host names and checks where WebSocket connections come from.
- Recordings stay in a local file. Nothing is sent to another service.

## Quality and performance

Every change is tested automatically.

| Check | Result |
|---|---|
| Python tests | 154 passed, about 96% of the code covered |
| Dashboard tests | 18 passed |
| Code style | No problems found |
| Docker on Linux | Both containers are built, a recording is made and a snapshot is taken |

Some tests start a real Python application and connect to it. One of them repeats the most important check: a hidden 50 ms stall
must be found, with the right file and line.

### What recording costs

The demo application was kept fully busy, which is the worst case. Six machines compared its requests per second with and without
TachyonPulse. The target is met only if the average loss plus two standard errors is below 2%.

| | Windows | Linux |
|---|---|---|
| No recording, measured twice (noise) | -0.7% ± 0.8 | -0.7% ± 0.7 |
| Light mode, 100 samples a second | +0.5% ± 0.7 | +2.4% ± 0.8 |
| Normal mode, 1000 samples a second | +9.0% ± 1.5 | +10.6% ± 0.8 |

Light mode found all 20 of 20 hidden 50 ms stalls. It can miss blocks shorter than 40 ms. A later test of two cheaper settings on six
Linux machines gave 1.9% ± 0.3 at best. That does not clearly pass, so the setting was not changed.

## Limits and next steps

What to know before using it, and what comes next.

### Known limits

- TachyonPulse and the application must use the same Python version, 3.15.
- It needs permission to read the other process. On Linux and macOS that is usually root.
- Two blocks of the same function less than 1 ms apart are counted as one.
- It supports the standard asyncio event loop, not uvloop.
- Normal mode slows a fully busy application by about 10%. Light mode is meant for live systems.
- Slow code is found only if it runs. If the application was hardly used while recording, the result says so.
- On a busy computer, calculations look slower than they are. From 60% processor use the results come with a warning.
- It was tested on a demo application, not yet on a large production system.

### Next steps

| Step | Why |
|---|---|
| Bring light mode under 2% on Linux | Meets the target on both systems |
| Test on other real applications | Shows how it behaves outside the demo |
| Send an alert when a freeze is caught | The team knows at once, for example by email |
| Support uvloop | Many production systems use it |

### Built with

Python 3.15, FastAPI, SQLite, React, Vite, d3-flame-graph, ReportLab, pytest, Ruff, Docker and GitHub Actions. The font is IBM
Plex. Claude Code, an AI coding assistant, helped with code, tests and documents.
