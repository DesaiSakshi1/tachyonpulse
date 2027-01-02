# TachyonPulse: Test Report

**Date:** 2 Jan 2027

**Version tested:** commit `8a3ef3c`, Windows 11, Python 3.15.3, Chrome. Linux is tested by GitHub in Docker.

**Result:** every planned feature works. One goal is only partly met: overhead under 2% (Windows yes, Linux no).

## 1. The model: V-model

The V-model pairs every planning step with a test. It fits this project because the requirements were fixed in the project document from
the start, and a review asks for proof of each one. The features were built in weekly increments, and each increment used this model
(see PROCESS.md). This report is the full check of the right side of the V, from the bottom to the top.

| Level | Question | How | Result |
|---|---|---|---|
| 1. Unit test | Does each function work? | pytest and `node --test` | Passed |
| 2. Integration test | Do the parts work together? | API, database and WebSocket tests, recordings of a real process | Passed |
| 3. System test | Does the finished program work for a user? | All commands (`tests/test_system.py`), every feature in Chrome | Passed |
| 4. Acceptance test | Is every requirement met? | The list in chapter 4 | 13 of 14 met, 1 partly |

## 2. Levels 1 and 2: unit and integration tests

| Check | Result |
|---|---|
| Python tests for levels 1 and 2 | 154 passed, 97% of the code covered |
| Dashboard tests | 18 passed |
| Code style (ruff, oxlint) | No problems |

## 3. Level 3: system test

**Command line.** 12 new automatic tests start the demo app and type the real commands. They check that:

- All three planted bugs are found in the normal, light and exact view: the 50 ms sleep, the big `json.loads()` and the calculation.
- The async view shows the coroutine that waits for the slow `json.loads()`.
- `attach`, `record`, `top`, `blockers`, `report`, `diff`, `snapshot`, `watch` and `serve` work.
- Nine kinds of wrong input give a clear message and never a Python traceback.
- `watch` catches the frozen app and names the lock it waits for.

**Dashboard.** A script used the page in Chrome like a visitor, with the demo app running. All 38 checks passed:

| Area | Checked |
|---|---|
| Recording | App list, all four views, no app chosen, a PID that does not exist |
| Result page | Blocking lines and source code, points and bar graph, arrow keys, search, filters, functions table, full screen and its exit button |
| Reports | PDF and HTML download |
| Compare, live, health | Two recordings compared, live pictures and alert, pause, snapshot by button, frozen app caught |
| Other | Light and dark mode, filter and delete with a question first, missing recording, six pages at phone width, no errors in the console |

**Security.** Another Host name is refused (400), a live stream from another website is refused (403), wrong values are refused (422) and
files outside the dashboard cannot be read (404).

**Website page.** Opened at desktop and phone width: all pictures load and nothing runs over the edge.

## 4. Level 4: acceptance test

The numbers are those of the requirements table in PROCESS.md.

| Requirement | Proof | Result |
|---|---|---|
| R1 Attach to a live PID without code changes | System test, real process | Met |
| R2 Demo app with leak, CPU and blocking bugs | System test calls all of them | Met |
| R3 Async view with await chains | System test, browser | Met |
| R4 Flame graph dashboard | Browser | Met |
| R5 Blocker detector with a limit | Unit and system test | Met |
| R5b Detector with `sys.monitoring` | System test, exact view | Met |
| R6 Find a hidden 50 ms sleep | System test | Met |
| R7 Overhead under 2% | BENCHMARKS.md: Windows 0.5%, Linux about 2.4% | **Partly** |
| R8 Compare two recordings | System test, browser | Met |
| R9 Live view every 2 seconds | Browser | Met |
| R10 Snapshot when the app hangs | System test, browser | Met |
| R11 Search, alerts, HTML report | Browser | Met |
| R12 Database | Integration tests | Met |
| R13 Deployment | GitHub builds and uses both Docker containers on every push | Met |

The overhead was not measured again for this report. The Linux numbers are from 30 Dec 2026, the Windows numbers from 26 Dec 2026.

## 5. Problems found

| Problem | Found by | Status |
|---|---|---|
| Recordings with very deep calls could not be opened | Trying other programs, 1 Jan | Fixed |
| Apps without an event loop were called "never blocked" | Trying other programs, 1 Jan | Fixed |
| The graph is cut into many pieces when an app starts a thread per request | Trying other programs, 1 Jan | Open, the numbers are right |
| Light mode costs about 2.4% on Linux | Benchmark | Open |

The full test on 2 Jan found no new fault in the program. Five browser checks failed in the first run because of mistakes in the test
script itself. After these were corrected, the whole run was repeated and passed.

## 6. Not tested

- macOS, and apps that use uvloop instead of the standard event loop.
- A large real company application.
- Closing full screen with the Esc key, which the test browser cannot press for real.
- Printing the PDF on a real printer.
- The public website address. It works after GitHub Pages is switched on in the settings.
