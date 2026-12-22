# Architecture

```mermaid
flowchart LR
    T[Running Python app<br/>PID] -->|reads memory from outside| S[sampler.py<br/>runs Tachyon]
    S -->|timeline with timestamps| B[blocker.py]
    S -->|stacks| F[folded.py]
    B --> R[recorder.py]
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
| `storage.py` | Saves profiles and blockers in SQLite |
| `diff.py` | Compares two recordings by each function's share of the samples |
| `recorder.py` | Joins the steps: sample, analyse, save. Shared by the CLI and the server |
| `processes.py` | Lists the running Python apps by name, without their arguments |
| `sources.py` | Says whose code a file is (own, library, Python) and reads the lines around a blocker |
| `live.py` | Turns one 2-second window into a live message (flamegraph, blockers, running total) |
| `server.py` | REST API, the live WebSocket `/api/live`, and the built dashboard |
| `cli.py` | `attach`, `record`, `top`, `blockers`, `diff`, `serve` |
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
- **The server only answers to this computer.** It can read other processes, so it listens on `127.0.0.1` and refuses
  other host names.

## Known limits

- Samples are 1 ms apart. Two blocks of the same coroutine with no sample between them are counted as one longer block.
- The blocker detector looks for asyncio's `Handle._run`. Other event loops (uvloop, on Linux) are not supported.
- Times are wall-clock: a sleeping thread also gets a wide bar.
