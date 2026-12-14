# CLAUDE.md — TachyonPulse (Infotact internship project)

You are helping **Sakshi Desai** (GitHub: DesaiSakshi1) build her Infotact Solutions internship project.
Read this whole file before doing anything. It is the single source of truth for this repo.

---

## 1. Who I am and how to work with me

- MCA student, Python developer (Python, FastAPI, React, pandas/ML). Working **solo** on this project.
- I will be **asked to explain this code in a technical viva** (10 marks). I must understand every line.
  So you must work in **teach-and-build mode**:
  1. Before coding, explain the plan for today's task in simple, plain English (beginner level, no jargon walls).
  2. Build in small pieces. After each piece, explain *what* it does and *why*, in 3–6 bullet points.
  3. Point out anything likely to be asked in the viva and give me a one-line answer I can say out loud.
  4. Never generate large amounts of code I haven't seen explained.
- Keep answers short and practical. Use step-by-step instructions ("Step 1 …").
- My machine is **Windows**. Give Windows-friendly commands (PowerShell / Git Bash). If something only works on
  Linux/macOS, say so and suggest WSL.

## 2. The project (from the official Infotact project document)

**Project 2 — "TachyonPulse": Zero-Overhead Production Async & Thread Profiler**
Domain: Observability, APM & Interpreter Internals.

**Problem:** Debugging performance problems in live production Python services — especially mixed
asyncio + multi-threaded backends — is painful. Traditional profilers like cProfile add massive overhead
(often 50%+) and need code changes or restarts, so they are unusable during live outages.

**Use case:** An SRE sees a p99 latency spike in a live FastAPI + background-worker microservice. Without
restarting, they point TachyonPulse at the process PID. Using Python 3.15's Tachyon sampling profiler
(PEP 799, `profiling.sampling`) and frame pointers (PEP 831), it attaches externally with zero code changes
and near-zero overhead. With `--async-aware` stack walking it isolates a rogue synchronous `json.loads()`
blocking the asyncio event loop inside a deeply nested coroutine, and renders a live interactive
**differential flamegraph** in the browser.

**Key modules (all must exist by the end):**
1. **External Sampler Engine** (Python 3.15 `profiling.sampling` / Tachyon) — attach to live PIDs and sample
   OS thread stacks and asyncio task trees without pausing the target.
2. **Event-Loop Blocker Detector** (`sys.monitoring`) — find coroutines that hold the event loop longer than a
   configurable threshold (e.g. > 20 ms).
3. **Differential Flamegraph Compiler** (Python; Rust optional) — aggregate raw stack samples into folded-stack
   format and compute before/after regressions.
4. **Live APM Dashboard** (React + d3-flame-graph) — stream real-time flamegraphs and hung-process thread dumps
   over WebSockets.

**Official week-wise plan:**
| Week | Interpreter internals | Visualization & APM UI |
|---|---|---|
| 1 | PID Attachment Engine: Python 3.15 CLI wrapper around `profiling.sampling` that attaches to any running Python PID and captures raw stack traces | Target Workload Simulator: chaotic FastAPI + asyncio app with deliberate memory leaks, CPU spikes, event-loop blockers |
| 2 | Async-aware walking: `--async-aware` stack reconstruction mapping coroutine await chains alongside OS thread dumps | Flamegraph UI: React dashboard + d3-flame-graph rendering static folded stacks |
| **Mid review** | **Overhead audit: benchmark target FastAPI with/without TachyonPulse attached; prove throughput drop < 2%** | **Detection check: prove TachyonPulse pinpoints a hidden 50 ms blocking `time.sleep()` inside an `async def` route without modifying target code** |
| 3 | Differential analysis: diff two profiling snapshots (commit A vs B) to highlight functions that regressed in CPU time | Live streaming: stream sampled stacks over WebSockets, update React flamegraph every 2 seconds |
| 4 | Hung-process snapshots: automatic one-shot dump when the target's health check times out; save full thread/coroutine tracebacks | Polish: search filtering, "Event Loop Blocker" alerts, exportable HTML performance reports |
| **Final review** | Deep mastery of Python 3.15 profiling, frame pointers, non-intrusive diagnostics | A lightweight self-hosted Datadog/Pyroscope alternative for modern Python |

## 3. How I am graded (Infotact rules) — optimise for these

Score is out of **70**; stipend needs **≥ 45/70** (target 60+).
- Mid review (35): project implementation 20 · viva 5 · attendance 5 · social-media video 5
- Final review (35): same split.
- Mid review evaluates: frontend, backend/API, **database integration**, working modules,
  **individual contribution**, architecture understanding, viva.
- Final review adds: frontend–backend integration, advanced features, code quality & structure,
  **deployment and working demonstration**.
- Review scoring weights: implementation 40% · **GitHub commit discipline 30%** · code quality & docs 20% · collaboration 10%.

**GitHub rules (mandatory for stipend, checked automatically by the Infotact dashboard on branch `main`):**
- Mid review: commits on **≥ 10 different days** in the 14 days before it.
- Final review: a commit on **every single day for 20 days** — no gaps. Missing 2 days = project incomplete.
- Only commits with **50+ changed characters** count. Several commits on one day = one day.
- Invalid: empty commits, single-character changes, duplicated commits, auto-generated spam.
- Therefore: **never build everything in one day.** Split work into daily, meaningful, self-contained commits
  (code, tests, docs, config all count). Each day must leave the repo working.
- Commit author email must be one verified on my GitHub account (check `git config user.email`).

**Key dates (IST):** project 10 Dec 2026 – 10 Jan 2027 · dashboard Week 1 = 10–17 Dec, Week 2 = 17–24 Dec ·
**mid review 27–30 Dec 2026** · final review ≈ early/mid Jan 2027 (to be confirmed).

**Rules:** work must be original (no copying other repos wholesale); project is confidential.
Deliverables at the end: source code, project documentation, project report, presentation (PPT),
evaluation/benchmark results, final demo.

## 4. Technical decisions (follow unless I say otherwise)

- **Python 3.15** (install with `uv`: `uv python install 3.15`). Use `profiling.sampling` (Tachyon) for sampling —
  do not reimplement low-level memory reading. Check the official docs before using any flag:
  https://docs.python.org/3/library/profiling.sampling.html — verify flags like `attach`, `dump`,
  `--async-aware`, `--flamegraph`, `-o`, `-d`, `-r` actually exist in the installed version.
  Check which output formats are available (collapsed/folded stacks are needed for the flamegraph).
- First thing: confirm Tachyon's PID attach works on my OS and what permissions it needs. If Windows is a
  problem, set up WSL and say so clearly.
- Backend: **FastAPI** (REST + WebSocket) in `tachyonpulse/server/`.
- **Database: SQLite** (via the standard `sqlite3` module or SQLModel) to store saved profiles, sessions,
  blocker alerts and diff results — this covers the "database integration" review criterion.
- Frontend: **React + Vite** in `dashboard/`, using **d3-flame-graph** for flamegraphs.
- Folded-stack format (`frame1;frame2;frame3 count`) is the internal exchange format between modules.
- Tests: **pytest** in `tests/`. Every module gets at least one meaningful test.
- Keep it simple. No extra frameworks, no premature abstraction. Clear names, short functions, docstrings.

## 5. Repo layout (current + planned)

```
tachyonpulse/          # profiler package
  __init__.py
  __main__.py          # python -m tachyonpulse
  cli.py               # EXISTS: `attach <PID>` wrapper around profiling.sampling
  sampler.py           # planned: run Tachyon, collect folded stacks (threads + async-aware)
  blocker.py           # planned: event-loop blocker detection (sys.monitoring / threshold)
  folded.py            # planned: parse/merge folded stacks, convert to d3-flame-graph JSON
  diff.py              # planned: differential profile (A vs B)
  storage.py           # planned: SQLite persistence
  hung.py              # planned: health-check watchdog + one-shot dumps
  report.py            # planned: HTML report export
  server/              # planned: FastAPI REST + WebSocket streaming
target_app/
  app.py               # EXISTS: chaotic FastAPI app (/fast /cpu /blocking /json-heavy /leak + bg thread)
  requirements.txt
dashboard/             # planned: React + Vite + d3-flame-graph
benchmarks/            # planned: overhead benchmark (with vs without profiler)
tests/                 # EXISTS: test_cli.py
docs/                  # architecture, weekly progress, report, viva notes
README.md
```

## 6. Daily workflow (do this every session)

1. `git pull`. Read `docs/PROGRESS.md` to see where we are.
2. Tell me today's task (one small, complete piece from the plan below) and explain it simply.
3. Build it, run it, add/extend a test, run `pytest`.
4. Update `docs/PROGRESS.md` (date, what was done, what I learned, next step) and README if needed.
   Also add the day to `docs/VIVA_REPORT.md` (simple words: what, how, why, problems, viva Q&A), then run
   `python tools/build_report.py` to rebuild `docs/TachyonPulse_Viva_Report.docx`.
5. Give me the exact commit command with a clear message describing real work, then `git push`.
6. End with 3 likely viva questions on today's work + short answers.

## 7. Day-by-day plan (adjust if behind; one commit-worthy piece per day)

Week 1 (10–17 Dec)
- 10 Dec ✅ repo skeleton, README, `cli.py` attach wrapper, test
- 11 Dec ✅/⏳ `target_app/app.py` chaotic FastAPI app
- 12 Dec install Python 3.15 + uv; verify Tachyon attach on the target app; document setup in README
- 13 Dec `sampler.py`: capture folded stacks from a PID to a file; test with a fixture
- 14 Dec `folded.py`: parse folded stacks → top functions table; tests
- 15 Dec CLI `record` + `top` commands; docs
- 16 Dec load generator script (httpx/asyncio) to hit target endpoints; Week 1 write-up
Week 2 (17–24 Dec)
- 17 Dec async-aware sampling (`--async-aware` if available) → coroutine await chains
- 18 Dec `blocker.py`: detect event-loop blocks > threshold; test that `/blocking` is caught
- 19 Dec `storage.py`: SQLite schema + save/load profiles; tests
- 20 Dec FastAPI server: REST endpoints for profiles; tests
- 21 Dec `dashboard/` React + Vite scaffold
- 22 Dec d3-flame-graph static view from `/api/profiles/{id}`
- 23 Dec **benchmark**: throughput with/without profiler → prove < 2% overhead; save results in docs
- 24 Dec **detection demo** of the 50 ms blocker; architecture doc; Week 2 write-up
Mid review prep (25–30 Dec): demo script, viva notes, keep committing daily (fixes, docs, tests)
Week 3 (≈24–31 Dec): `diff.py` differential flamegraph; WebSocket live streaming every 2 s
Week 4 (≈31 Dec–7 Jan): hung-process watchdog + dumps; search, blocker alerts, HTML report; polish
Final (≈7–10 Jan): deployment (Docker Compose), final report, PPT, demo video, viva notes
**Commit every single day from now to the final review — weekends and holidays included.**

## 8. Documentation I need (keep updated as we go)

- `README.md` — overview, setup, usage, screenshots
- `docs/ARCHITECTURE.md` — modules, data flow diagram (Mermaid), design decisions
- `docs/PROGRESS.md` — daily log (feeds my weekly dashboard write-ups)
- `docs/BENCHMARKS.md` — overhead + detection results with numbers
- `docs/VIVA_NOTES.md` — likely questions + simple answers (GIL, asyncio event loop, sampling vs tracing,
  folded stacks, flamegraphs, why time.sleep in async is bad, how attach-by-PID works, overhead measurement)

## 9. Things you must never do

- Never commit secrets, `.env`, `node_modules`, venvs, or generated profile dumps (keep `.gitignore` updated).
- Never make fake/empty commits or rewrite pushed history.
- Never claim something works without running it.
- Never dump a huge feature in one go — keep the daily rhythm.
