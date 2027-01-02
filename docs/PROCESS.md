# How TachyonPulse is built

This file explains the development process: which software engineering model I use and why, how every
requirement is tested, what "done" means, and the risks I track.

## 1. The model: incremental delivery, with the V-model inside each increment

**Incremental model.** The project is delivered in weekly increments, matching the official week-wise plan.
Every increment adds one working piece (attach, async view, diff, streaming, ...) and leaves the whole tool
working. This fits the internship rules: a commit every day, a demo at the mid review, more at the final review.

**V-model inside each increment.** Before I write code, I decide how it will be checked. Each step on the left
of the V has a matching test on the right:

| Left side: plan | Right side: check |
|---|---|
| Requirement (from the official project document) | Acceptance test: the review check or a real-process demo |
| The finished program | System test: every command (`tests/test_system.py`) and every feature in the browser |
| Design (module and data flow, in ARCHITECTURE.md) | Integration test: API tests and the live attach test |
| Code (one small function, one job) | Unit test: pytest or `node --test` |

**Risk first, from the spiral model.** The riskiest items are done early, so there is time to react. Example:
on day 1 I checked that Tachyon can attach to a process on Windows without Administrator rights, before
building anything on top of it.

**Why not pure waterfall?** Waterfall plans everything first and tests at the end. Here the requirements are
fixed, but the technology (Python 3.15 Tachyon) is new, so surprises are likely. Two of them happened: Tachyon
cannot combine async and all-threads mode, and folded stacks lose timing. With increments, each surprise
changed one week's design, not the whole project.

## 2. Definition of done

A piece of work is done only when all of these are true:

1. It meets its requirement in the traceability table below.
2. Unit tests are written for new logic, and they failed before the code existed (test first where possible).
3. `python -m ruff check .` and `python -m ruff format --check .` find nothing (PEP 8).
4. `python -m pytest --cov=tachyonpulse` passes with at least 90% coverage.
5. Dashboard: `npm run lint`, `npm test` and `npm run build` pass.
6. Anything visible was checked in a real browser at desktop (1280 px) and phone (375 px) size.
7. GitHub Actions CI is green after the push.
8. README, ARCHITECTURE, PROGRESS and the viva report are updated.

Points 3 to 5 and 7 run automatically on every push (`.github/workflows/ci.yml`).

## 3. Requirements traceability

Each requirement from the official project document, where it lives in the code, and how it is proven.

| ID | Requirement | Code | Proof | Status |
|---|---|---|---|---|
| R1 | Attach to a live PID with zero code changes | `sampler.py`, `cli.py attach` | `test_live_attach.py` (real process) | Done |
| R2 | Chaotic FastAPI target app (leak, CPU, blocker) | `target_app/app.py` | Used by the live demo and benchmark | Done |
| R3 | Async-aware await chains | `sampler.record_async` | Async view in the dashboard | Done |
| R4 | Flamegraph dashboard (React + d3-flame-graph) | `dashboard/` | `lib.test.js`, browser check | Done |
| R5 | Event-loop blocker detector, configurable threshold | `blocker.py` | `test_blocker.py`, live test finds the 50 ms sleep | Done (samples) |
| R5b | Blocker detector with `sys.monitoring` | `exact.py`, `probe.py` (placed with `sys.remote_exec`, PEP 768) | `test_exact.py` (one test on a real process), browser check | Done |
| R6 | Mid review: find a hidden 50 ms `time.sleep()` | `blocker.py` | `test_live_attach.py`, BENCHMARKS.md | Passed |
| R7 | Mid review: throughput drop under 2% | `benchmarks/overhead.py` | BENCHMARKS.md | Partly: Windows light mode only |
| R8 | Differential flamegraph (before vs after) | `diff.py`, `Compare.jsx` | `test_diff.py`, browser check | Done |
| R9 | Live streaming over WebSockets, update every 2 s | `live.py`, `server.py /api/live`, `Live.jsx` | `test_live.py` (7 tests, one on a real process), browser check | Done |
| R10 | Hung-process snapshot when the health check times out | `hung.py` (`profiling.sampling dump`), `Health.jsx` | `test_hung.py` (one test on a real process), browser check | Done |
| R11 | Search, blocker alerts, HTML report export (and PDF) | `Workspace.jsx`, `Live.jsx`, `report_html.py`, `report.py` | `profile.test.js`, `test_report.py`, browser check | Done |
| R12 | Database integration | `storage.py` (SQLite, foreign keys, index) | `test_server.py` | Done |
| R13 | Deployment and working demo | `Dockerfile`, `compose.yaml` | CI job `docker`: builds both containers on Linux and records the demo app | Done |

The full run of all levels is in TEST_REPORT.md.

## 4. Risks

| Risk | Effect | What I do about it |
|---|---|---|
| Overhead is above 2% on Linux and in normal mode (R7) | A mid review check is only partly met | Light mode for live apps; report the honest numbers with their error |
| Missing a commit day | Not eligible for a review | Commit every day between 05:30 and 23:59 IST (the portal counts days in UTC) |
| `sys.remote_exec` needs the same Python version and permissions | R5b may not work everywhere | Keep the sampling detector as the default; the monitoring one is an extra check |
| WebSockets keep the recording process busy | Dashboard slows down | Stream from a background task, send only changes every 2 s |

## 5. Plan (one real commit a day, 05:30 to 23:59 IST)

| Day | Work |
|---|---|
| 19 Dec | One-page website |
| 20 Dec | Process documents, field checks in the dashboard, coverage gate in CI |
| 20 Dec | Live streaming over WebSockets (server, dashboard, tests) |
| 22 Dec | App picker and the new dashboard |
| 23 Dec | HTML report, hung-app snapshots, `sys.monitoring` detector, website pictures |
| 24 to 26 Dec | Overhead benchmark on GitHub's machines, mid review demo practice |
| 24 Dec | Docker Compose, tested on Linux in CI |
| 25 and 26 Dec | Website, light mode, product report, slides and demo video |
| 27 to 31 Dec | Trying the tool on other real apps |
| 1 to 6 Jan | Fixes from the mid review, more tests |
| 7 to 10 Jan | Last updates to the report and slides, viva practice |
