# Weekly write-ups

The mid write-ups for the Infotact portal (Project progress, Write-ups). Each one matches the commits of its week.

## Week 1: 10 to 16 Dec 2026

**Built**
- `python -m tachyonpulse attach <PID>`: attaches to a running Python app by its process ID and records its call
  stacks about 1000 times a second with Python 3.15's built-in profiler (Tachyon). The app needs no code changes
  and no restart. Async mode (`--async-aware`) and input checks.
- A demo FastAPI app with planted bugs: a blocking `time.sleep()` inside `async def`, CPU work on the event loop,
  a large hidden `json.loads()`, a memory leak and a background thread.
- A blocker detector that finds every moment the asyncio event loop was held for more than 20 ms and names the line.
  It found the planted 50 ms sleep at the exact line (blocks of 47 to 49.5 ms).
- SQLite storage, a FastAPI REST API, and a React dashboard with a flamegraph (d3-flame-graph), blocker table and
  recording form.
- An overhead benchmark, an architecture document and 34 tests, including a real attach to a live process.

**Blockers and fixes**
- Tachyon cannot record async await chains and all threads in one run, so the tool records them as two modes.
- Tachyon only attaches to the same Python version, so both sides must run Python 3.15.
- Folded stacks lose timing, so the threads mode records in Gecko format, which keeps the time of every sample.

**Learned**
- How a sampling profiler reads another process's memory from outside, and how asyncio runs work through
  `Handle._run()`.
- A benchmark needs a control round, or noise looks like a result. The first overhead result was not clear.

## Week 2: 17 to 23 Dec 2026

**Built**
- Dashboard redesign: recording countdown, saved profiles with search and delete, summary cards, a timeline of
  every block, severity colours, loading and error states. New `DELETE /api/profiles/{id}` route.
- Compare two recordings: a `diff` command, `GET /api/diff` and a dashboard view that shows which functions take
  more or less of the time, by share of samples, so recordings of different lengths compare fairly.
- Database fixes: foreign keys switched on and an index on `blockers(profile_id)`.
- Clean code pass: ruff (PEP 8 check and format), named constants instead of magic numbers, type hints on every
  function.
- GitHub Actions CI: style check, all tests and the dashboard build run on every push.
- Live view: a WebSocket sends a new flamegraph every 2 seconds, with pause and blocker alerts.
- New dashboard: pick the app by name, 3D flamegraph, search, "Only my code", and the source line of every block.
- HTML report: one recording as a single file to share.
- Hung-app snapshots: when the health check gets no answer, the tool saves the line every thread and task is stuck on.
- Exact blocker detector with `sys.monitoring`, placed into the running app with `sys.remote_exec`.
- 111 Python tests and 16 dashboard tests.

**Blockers and fixes**
- In the compare view every bar was red, because thread ids change each time the app starts. Threads are now
  matched by the first function they run, with a test.
- Two requests could upgrade an old database at the same moment and one failed. The upgrade now takes a lock.

**Learned**
- SQLite ignores `REFERENCES` unless `PRAGMA foreign_keys = ON` is set on each connection.
- After a blocker is fixed, the event loop's waiting function grows, because thread mode counts waiting as time.
- A frozen app cannot run any code, so its state must be read from outside.

**Next:** a clean rerun of the overhead benchmark (under 2% is not proven yet) and Docker Compose.

## Week 3: 24 to 30 Dec 2026 (so far)

**Built**
- Docker Compose: one command starts the demo app and the profiler in two Linux containers. CI builds them on every push,
  records the demo app with both detectors and takes a snapshot.
- Project website finished, with a workflow that publishes it through GitHub Pages.
- Overhead measured on six machines. Light mode added: 0.5% on Windows (goal met), 2.4% on Linux (goal missed).
- Product report, slides and a demo video.
- Recordings download as a professional PDF report, made for black and white printers. The dashboard has a light mode, and
  its timelines can be shown as points or as a bar graph.
- HTML report next to the PDF, a warning when the computer was too busy or the app was hardly used, and a full screen button.
- Two cheaper light mode settings tried on six Linux machines. Neither clearly passes (best: 1.9% ± 0.3).
- Recording only the main thread, tried twice on ten Linux machines: passed once, failed the fairer second run (2.1% ± 0.25).

**Next:** try TachyonPulse on other real apps. The 2% goal on Linux is still open.
