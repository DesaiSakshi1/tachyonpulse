# Architecture

```mermaid
flowchart LR
    T[Running Python app<br/>PID] -->|reads memory from outside| S[sampler.py<br/>runs Tachyon]
    S -->|timeline with timestamps| B[blocker.py]
    S -->|stacks| F[folded.py]
    B --> R[recorder.py]
    T -->|probe inside the app, only with --exact| X[exact.py]
    X --> R
    T -->|health check fails| H[hung.py]
    H --> D
    F --> R
    R --> D[(SQLite<br/>storage.py)]
    D --> A[server.py<br/>FastAPI]
    A --> W[React dashboard<br/>d3-flame-graph]
    C[cli.py] --> R
    A --> R
```

| File | One job |
|---|---|
| `sampler.py` | Runs `python -m profiling.sampling attach` and reads its output |
| `folded.py` | Counts stacks, ranks functions, builds the flamegraph tree |
| `blocker.py` | Finds coroutines that hold the event loop longer than a limit |
| `exact.py`, `probe.py` | Exact detector: puts a small `sys.monitoring` probe into the app, waits for its answer |
| `hung.py` | Checks a health page and saves a snapshot of all threads and tasks when the app stops answering |
| `report.py` | One recording as a printable PDF report (ReportLab) |
| `report_html.py` | The same recording as one HTML file that opens in any browser |
| `report_design.py`, `fonts/` | The look of every report, only black ink for office printers: fonts, cover, tables and charts |
| `storage.py` | Saves profiles, blockers and snapshots in SQLite |
| `diff.py` | Compares two recordings by each function's share of the samples |
| `recorder.py` | Joins the steps: sample, analyse, save. Shared by the CLI and the server |
| `processes.py` | Lists the running Python apps by name, without their arguments |
| `sources.py` | Says whose code a file is (own, library, Python) and reads the lines around a blocker |
| `live.py` | Turns one 2-second window into a live message (flamegraph, blockers, running total) |
| `server.py` | REST API, the WebSockets `/api/live` and `/api/watch`, and the built dashboard |
| `cli.py` | `attach`, `record`, `top`, `blockers`, `diff`, `report`, `snapshot`, `watch`, `serve` |
| `dashboard/` | React page. `Workspace.jsx` (flamegraph, functions, details) is shared by a recording and the live view. `profile.js` holds the tree logic without React, so Node can test it |

## Design decisions

- **Two views, two recordings.** Tachyon cannot combine `--async-aware` with `--all-threads`. The *threads* view
  shows all threads and finds blockers. The *async* view shows full await chains.
- **The threads view records in Gecko format.** Folded stacks only have counts. Gecko keeps the time of every sample,
  so one recording gives both the flamegraph and the length of each block.
- **How a block is found.** asyncio runs all work through `Handle._run()`. If the same coroutine is under it in sample
  after sample, the loop was busy for that whole time. Library code is skipped, so the report names the app's own line.
- **Live view = short windows back to back.** Each 2-second window is a separate Tachyon run, sent over a WebSocket.
  The run happens in a worker thread so the server keeps answering. The server checks the page's Origin, because
  browsers do not apply CORS to WebSockets, and stops recording when the browser leaves.
- **Compare shares, not counts.** Two recordings rarely have the same length, so `diff.py` compares the percentage
  of samples each function was running in. Threads are matched by the first function they run, because thread ids
  change on every restart.
- **Database rules are enforced.** `PRAGMA foreign_keys = ON` on every connection, so a blocker cannot point to a
  missing profile, and an index on `blockers(profile_id)` so loading a profile does not scan the whole table.
- **Light mode for live apps.** `--light` takes 100 samples a second instead of 1000. The profiler competes with the app
  for the processor, so fewer samples cost less. Blocks shorter than 40 ms can then be missed.
- **Two detectors, the outside one is the default.** Samples never touch the app. `--exact` runs code inside it
  (`sys.remote_exec`, PEP 768), so the user must choose it. The probe times each step of the app's own coroutines,
  switches itself off for every other function, blames only the innermost blocker, and removes itself at the end.
- **A snapshot is read from outside.** A frozen app cannot run code, so `sys.remote_exec` would wait forever. Tachyon's
  `dump` reads its memory instead. One freeze gives one snapshot, not one every 2 seconds.
- **Health checks go only to this computer** (`http` on 127.0.0.1 or localhost), so the tool cannot be used to call
  other machines.
- **Database upgrades take a lock** (`BEGIN IMMEDIATE`), so two requests cannot add the same column twice.
- **Docker: two containers that share three things.** The profiler container shares the app's process list and network,
  has the `SYS_PTRACE` permission, and shares `/tmp` for the exact detector's probe file. Both use one image, because
  Tachyon needs the same Python on both sides. Ports are published on 127.0.0.1 only.
- **The server only answers to this computer.** It can read other processes, so it listens on `127.0.0.1` and refuses
  other host names.

## Known limits

- Samples are 1 ms apart. Two blocks of the same coroutine with no sample between them are counted as one longer block.
- The blocker detector looks for asyncio's `Handle._run`. Other event loops (uvloop, on Linux) are not supported.
- The exact detector misses a block that is still running when the recording ends.
- The exact detector sees `async def` code only, and cannot enter an app started with remote debugging switched off.
- Times are wall-clock: a sleeping thread also gets a wide bar.
- Wall-clock times grow when other programs use the processor. `recorder.py` measures the load of the whole computer while it
  samples. From 60% on, the dashboard, the PDF and the command line show a warning.
