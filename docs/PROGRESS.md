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
