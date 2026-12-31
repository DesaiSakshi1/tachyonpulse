# TachyonPulse: Work Distribution Document

**Date of this document:** 29 Dec 2026

**Project:** TachyonPulse, a zero-overhead async and thread profiler for live Python apps

**Batch and group:** Batch 24.1, Group 6, Python Development

**Project period:** 10 Dec 2026 to 10 Jan 2027

**Repository:** github.com/DesaiSakshi1/tachyonpulse, branch `main`

## 1. Team

| Member | Role | Share of the work |
|---|---|---|
| Sakshi Santosh Desai | Solo worker: team lead, developer and tester | 100% |

I work alone on this project. A solo worker may commit straight to `main`, so there are no separate member branches.

## 2. Work by week

Every task is assigned to Sakshi Santosh Desai.

| Week | Tasks | Status |
|---|---|---|
| Week 1, 10 to 16 Dec | Attach to a running app by PID, demo app with planted bugs, blocker detector, database, API, first dashboard | Done |
| Week 2, 17 to 23 Dec | Async view, flame graph dashboard, compare two recordings, live view, app freeze snapshots, exact detector, automatic tests on GitHub | Done |
| Week 3, 24 to 30 Dec | Docker, website, overhead measurements, light mode, PDF and HTML reports, slides, product report, demo video | Done |
| Week 4, 31 Dec to 6 Jan | Try the tool on other real apps, fix what that shows, last tests and documents | In progress |
| Final review, 5 to 10 Jan | Demonstration, viva, final submission | Planned |

Some work was finished earlier than the official plan: comparing recordings, the live view and the freeze snapshots belong to
Weeks 3 and 4.

## 3. Work by area

| Area | Main files | Member |
|---|---|---|
| Recording and analysis | `sampler.py`, `blocker.py`, `exact.py`, `diff.py`, `hung.py` | Sakshi |
| Server and database | `server.py`, `live.py`, `storage.py` | Sakshi |
| Dashboard and website | `dashboard/`, `site/` | Sakshi |
| Tests and measurements | `tests/`, `benchmarks/`, `.github/workflows/` | Sakshi |
| Documents and presentation | `docs/`, `README.md` | Sakshi |

## 4. How the work is tracked

- Every working day ends with a commit that describes real work.
- `docs/PROGRESS.md` is the daily log. `docs/WEEKLY.md` holds the weekly write-ups.
- GitHub runs all tests after every push.
- Tools: Claude, an AI assistant, helped with code and documents. The commits up to 29 Dec 2026 name it as co-author.

## 5. Changes

| Date | Change |
|---|---|
| 29 Dec 2026 | First version. If the team or the tasks change, this document is updated. |
| 31 Dec 2026 | Week 3 is done, Week 4 has started. |
