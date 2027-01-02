# Progress log

## 10 Dec 2026

**Done**
- Initial project setup: README with goals, structure and week plan; package skeleton (`tachyonpulse/`,
  `target_app/`, `dashboard/`, `docs/`, `tests/`); `pyproject.toml`.
- `cli.py`: first `attach <PID>` wrapper around `python -m profiling.sampling`, with optional `--flamegraph`.
- One test for the command builder.

**Next**
- Choose the output format the other modules will share; add validation and more tests.

## 11 Dec 2026

**Done**
- Read the official Python 3.15 `profiling.sampling` docs: confirmed `attach`, `dump`, `--async-aware`,
  `--collapsed`, `-d`, `-r`, `-o` exist; Windows needs Administrator rights; profiler and target must both be 3.15.
- `cli.py` now records **folded stacks** (`--collapsed`, our internal exchange format) to a file with `-o`,
  supports `--async-aware`, and rejects Python < 3.15 and non-positive PID/duration.
- `tests/test_cli.py`: 6 tests (command building, async flag, bad input, Python version check), all passing.
- README: Windows setup, admin requirement, usage. Added CLAUDE.md, this log, pytest config.

**Learned**
- Tachyon is a *sampling* profiler: it reads the target's stack from outside ~1000 times/s instead of
  tracing every call, which is why overhead is tiny.
- `--async-aware` cannot be combined with `--all-threads`, so thread and coroutine views need separate runs.

**Next**
- Install uv + Python 3.15, run a real `attach` as Administrator against a small script.
- Build `target_app/app.py` (chaotic FastAPI app).

## 14 Dec 2026

No work was committed on 12 and 13 Dec. Today covered the rest of the Week 1 and Week 2 plan.

**Done**
- Installed uv and Python 3.15.3. First real attach to a live process: works.
- `target_app/`: FastAPI app with deliberate bugs (CPU, blocking sleep, hidden json.loads, leak, worker thread).
- `sampler.py`, `folded.py`, `blocker.py`, `storage.py`, `recorder.py`, `server.py`; CLI `record`, `top`, `blockers`, `serve`.
- `dashboard/`: React + d3-flame-graph, tested in the browser.
- 34 tests pass, including a real attach to a live process.
- Dashboard redesign: dark theme, recording countdown, profile cards with search and delete, summary cards,
  block timeline, severity colours, start page, loading and error states. New `DELETE /api/profiles/{id}` route and
  `longest_ms` in the list. 35 Python and 3 JavaScript tests pass (`npm test` in `dashboard/`).
- `site/`: one-page website made with the Hallmark design skill (Console theme). Plain HTML and CSS, real dashboard
  screenshots, only tested claims. Hallmark's checker: 0 failures. Local only, not published.
- Before and after check: with `time.sleep(0.05)` 4 blocks, 48.6 to 49.5 ms; with `await asyncio.sleep(0.05)` no blocks.
- Detection check passed: hidden 50 ms sleep found at the exact line (47 to 49 ms).
- Overhead benchmark written and run: **inconclusive**, noise on battery power is as big as the effect.

**Learned**
- Attaching to my own process works without Administrator rights on this laptop.
- Folded stacks lose time information; the Gecko format keeps it.
- A benchmark needs a control round, or noise looks like a result.

**Next**
- Repeat the overhead benchmark plugged in with other programs closed.
- Week 1 write-up for the dashboard (by 17 Dec).
- Week 3: `diff.py`, then live streaming over WebSockets.

## 18 to 19 Dec 2026

No work on 15 to 17 Dec.

**Done**
- 18 Dec: dashboard redesign and delete route committed.
- `diff.py`: compare two recordings by share of samples. CLI `diff`, API `GET /api/diff`, dashboard compare view
  (table plus flame graph coloured by change). Threads are matched by their first function, not their id.
- Database: index on `blockers(profile_id)`, foreign keys switched on. Both have tests.
- `docs/WEEKLY.md` (portal write-ups) and `docs/DEMO.md` (5-minute review script).
- 45 Python and 4 JavaScript tests pass.

- From classes 3 and 4: ruff (PEP 8 check and format, 0 problems), named constants instead of magic numbers,
  type hints on every function, GitHub Actions CI (`.github/workflows/ci.yml`).

**Learned**
- SQLite ignores `REFERENCES` unless `PRAGMA foreign_keys = ON` is set on each connection.
- In thread mode, a fixed blocker makes the waiting function grow. Waiting is counted as time.

**Next**
- Live streaming over WebSockets.
- Repeat the overhead benchmark plugged in with other programs closed.
- Night: `docs/PROCESS.md` (incremental + V-model, definition of done, requirements traceability R1 to R13, risks,
  plan). Coverage gate in CI (93%, fails under 90%). UX audit of the dashboard: added field checks on blur with
  clear messages, tested in the browser and in `lib.test.js` (5 dashboard tests).

## 20 Dec 2026
- Live view (R9): WebSocket `/api/live` sends a flamegraph of the last 2 seconds, every 2 seconds. Origin check,
  input check, stops when the browser leaves. Tests first: 7 in `test_live.py` (one on a real process), 52 in total,
  coverage 93%. Dashboard: Watch live button and `Live.jsx`; tested in Chrome at 1280 and 375 px.
- Found in the browser, not by tests: uvicorn needs `websockets`; added as a dependency.
- Night: dashboard rebuilt as a workspace. App picker (`processes.py`), own/library/Python code (`sources.py`), search,
  only my code, hide waiting, function details, source around a blocker, live history with pause.
  Pure logic is in `profile.js`. 74 Python tests (94% coverage), 14 dashboard tests, checked in Chrome at 375, 1280
  and 1440 px.
- Measured and fixed: listing apps took about 1 s of CPU per request; now about 0.01 s.
- Late night: hologram look. `Hologram.jsx` (turn the flamegraph in 3D with CSS), target lock, dot timeline, live area
  graph, `Core.jsx` (last recording as rings). Dark theme only. 15 dashboard tests; checked in Chrome.

## 22 Dec 2026
- App picker and hologram dashboard committed. No commit on 21 Dec.

## 23 Dec 2026
- `report.py` (R11): one recording as a single HTML file. API, `report` command, Download report button. 9 tests.
- `hung.py` (R10): health check every 2 s; when the app stops answering, one snapshot of every thread and task.
  Commands `snapshot` and `watch`, WebSocket `/api/watch`, Health and Snapshot pages, `/hang` in the demo app.
- `exact.py` and `probe.py` (R5b): exact block times with `sys.monitoring`, placed with `sys.remote_exec`.
  On the demo app it measured the 50 ms sleep as 50.1 to 51.1 ms; samples gave 33.9 to 63.3 ms.
- Found in the browser and fixed: two requests could upgrade an old database at the same time and one failed.
- Website: new pictures and the dashboard's colours. 111 Python tests, 16 dashboard tests; CI fails under 90% coverage.
- `probe.py` is left out of the coverage number: Python does not trace `sys.monitoring` callbacks.

**Next**
- Overhead benchmark, plugged in with other apps closed. Docker Compose.

## 24 Dec 2026
- Docker (R13): `Dockerfile`, `compose.yaml`, and a CI job that builds both containers on Linux, records the demo app
  with both detectors and takes a snapshot. `serve --host` for use inside a container; the default stays 127.0.0.1.
- Fixed a test that depended on the laptop's speed: on battery its loop was longer than the recording.
- Overhead benchmark not run: the laptop was on battery.

**Next**
- Overhead benchmark, plugged in with other apps closed.

## 25 Dec 2026
- Website finished: complete-freeze section with a real picture, feature list, Docker command, tab icon, share image.
  Checked in Chrome at 375, 768, 1280 and 1920 px, with the keyboard, and with scripts switched off.
- `.github/workflows/pages.yml` publishes `site/` with GitHub Pages. It waits until Pages is switched on in the settings.

## 26 Dec 2026 (night)
- Overhead measured on GitHub's machines (R7). Normal mode costs a fully busy app about 10%. New light mode
  (`--light`, 100 samples/s): 0.5% on Windows, so the goal is met there; 2.4% on Linux, so it is not.
- Light mode is in the CLI, the API, the live view and the dashboard. It finds 20 of 20 hidden 50 ms sleeps.
- Fixed: our own profiler was listed as an app while it recorded. Found by watching the demo video.
- `docs/FINAL_REPORT.md` with its Word file, slides, and a 100 second demo video. 114 Python tests.

## 27 Dec 2026
- Looking for a cheaper light mode on Linux (R7). The benchmark can now also test Tachyon's compact binary format (`100b`).
- Two ideas are being measured on six Linux machines: 75 samples/s instead of 100, and the binary format.
  This run only picks a setting. A second, new run decides if it passes, so a lucky result cannot win.
- On my laptop the hidden 50 ms sleep was found 20 of 20 times at 75 samples/s, in both formats.
- The Website workflow no longer fails while GitHub Pages is off. It skips publishing and leaves a warning.

- Result (six Linux machines): 75 samples/s costs 1.9% ± 0.3, binary 2.1% ± 0.3, light mode 2.7% ± 0.3. None passes the
  rule (mean plus two standard errors below 2%), so light mode was not changed. The goal stays open on Linux.
- `report.py`: the report is now an A4 PDF instead of a web page. The first layout was too plain, so I made it again the same day:
  cover drawn from the recording, summary with big numbers, findings with bars and priority, flame graph, action plan, sign-off.
- The reports use only black ink, because offices rarely print in colour. Solid, striped and empty shapes show the priority.
  Checked as a 300 dpi black and white print: about 5% of a page is ink. A test fails if a colour or grey comes back.
- `report_design.py`: the look of all reports in one place (colours, fonts, tables, charts). IBM Plex fonts are in the package.
- Dashboard: light mode with a switch in the header. The choice is remembered.
- Fixed: the rings on the start page caused a sideways scroll bar.
- Dashboard: both timelines (recording and live) can be shown as points or as a bar graph. The choice is remembered.
- Fixed: a PID copied from an old recording gave an unclear error. The message now says that the app has ended and what to do.
  The recordings list marks every app as running or closed.
- `docs/PRODUCT_REPORT.md` replaces the old final report. `tools/build_report.py` makes its PDF with the same design.
- New demo video with the light mode, the bar graph and the PDF report. 126 Python tests, 18 dashboard tests.

- Warning for a busy computer: every recording saves how busy the processor was. From 60% on, the recording page, the compare page,
  the PDF and the command line say that the times can be too long. The limit comes from a measurement (docs/BENCHMARKS.md, part 3).
- Full screen button on both timelines, to show only the graph in a meeting. It stays on the same page. The exit button or Esc closes it.
- Now 134 Python tests, 18 dashboard tests.

## 29 Dec 2026
- Fixed: a recording of an app that nobody used said "Nothing blocked the event loop", which looks like good news. Now the page,
  the PDF and the command line say that the app did almost nothing and ask for a new recording.
- The limit is 1% working time. Measured on the demo app: 0.1 to 0.3% with no visitors, 0.9% with 20 fast requests a second,
  5.5% with one slow request a second.
- Fixed two tests that could fail for the wrong reason: one when two test runs share the computer, one on a very busy laptop.
- Compared the project with the official documents. The plan asks for an HTML report, but since 27 Dec there was only a PDF. The HTML
  report is back (`report_html.py`), in the same black and white style. The recording page has a button for each.
- Added `docs/WORK_DISTRIBUTION.md` with a Word version. `CLAUDE.md` (internal notes) is no longer in the repository.
- Overhead on Linux: recording only the main thread passed the 2% rule once (0.9% ± 0.4 on ten machines), but the control round was off by
  1.2%, so it does not count yet. A second, fairer run is prepared.
- Now 148 Python tests, 18 dashboard tests.

## 31 Dec 2026
- Read the second Linux run (ten machines, started by the push of 30 Dec). Recording only the main thread costs 2.1% ± 0.25, so it does
  not pass the 2% rule. The first pass was luck: that day the rounds without a profiler were slow.
- Light mode stays as it is. The goal is met on Windows (0.5%) and open on Linux (about 2.4%).
- Learned: fix the rule before the measurement, and measure a good result twice.

## 1 Jan 2027
- Tried TachyonPulse on programs I did not write: Python's own file server (`http.server`) and documentation server (`pydoc`), and on
  its own server. The thread recordings worked on all three.
- Found and fixed: the first two have no asyncio event loop, but the result said "Nothing blocked the event loop. The application could
  always answer." Now the page, the PDF, the HTML report and the command line say that the app ran no event loop.
- Found and fixed: a recording of `pydoc` could not be opened (error 500). Its calls are 60 levels deep, and FastAPI's JSON writer already
  fails at 50. The two endpoints that send a flame graph now use Python's own `json`. Tested with 900 levels.
- Found, not fixed yet: `http.server` starts a new thread for every request, so its flame graph is cut into many small pieces.
- Known limit: the exact detector could not run in `pydoc`, because the main thread there only waits. It says so.
- Now 154 Python tests, 18 dashboard tests.

## 2 Jan 2027
- Tested the whole project with the V-model, level by level: unit, integration, system, acceptance. The result is in `docs/TEST_REPORT.md`.
- New `tests/test_system.py`: 12 tests that type the real commands while the demo app runs. All planted bugs are found.
- Every feature of the dashboard was used in Chrome: 38 checks passed. No new fault in the program.
- Still open: overhead on Linux (about 2.4%), and many small pieces in the graph when an app starts a thread per request.
- Now 166 Python tests, 18 dashboard tests.

**Next**
- Put threads that do the same work together in the flame graph.
- Try TachyonPulse on a real open source web app.
