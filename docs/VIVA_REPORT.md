# TachyonPulse: My Project Journal and Viva Guide

**Name:** Sakshi Santosh Desai

**Internship:** Infotact Solutions, Python Development (10 Dec 2026 to 10 Jan 2027)

**Project:** TachyonPulse, a zero-overhead profiler for live Python apps

**Last updated:** 14 Dec 2026

## How to use this report

This report is written in simple words so I can read it, understand it and say it out loud in my viva.

- **Part A** explains the project and the basic ideas.
- **Part B** is a day-by-day diary: what I did, how I did it and why.
- **Part C** is a list of viva questions with short answers.

Lines in a shaded box are ready-made answers I can say in the viva.

# Part A: The project in simple words

## The problem

Imagine a food delivery website written in Python. Suddenly it becomes slow for some users. The team needs to find which part of the code is slow, **while the website is still running**, because they cannot switch it off during a busy hour.

Old tools (like `cProfile`) have two big problems:

- They slow the app down a lot, often by 50% or more.
- You usually have to change the code or restart the app to use them.

So they are not useful when a live website is having trouble.

## My solution: TachyonPulse

TachyonPulse connects to a Python app that is **already running**. It only needs the app's process number (PID). Then, about 1,000 times every second, it quietly looks at what the app is doing and writes it down. From these notes it draws a picture (a **flamegraph**) that shows where the time is going.

It does not change the app's code and does not restart it. My goal is to slow it down by less than 2%. I have built the test for this, but it is not proven yet (see 14 Dec).

> In the viva I can say: "TachyonPulse attaches to a running Python app by its PID, takes about 1,000 quick snapshots per second of what the code is doing, and turns them into a flamegraph, without changing or restarting the app."

## A simple example to explain it

Think of a doctor checking a patient. The doctor does not open up the patient. The doctor just checks the pulse many times and learns what is happening inside. TachyonPulse does the same with a running program: it checks its "pulse" (the current function being run) again and again, from the outside.

## Key words explained simply

| Word | Simple meaning |
|---|---|
| Process | A program that is running on the computer. |
| PID | Process ID. A number Windows gives every running program, like a roll number. |
| Profiler | A tool that tells you which parts of your code take the most time. |
| Tracing profiler | Records every single function call. Very exact, but very slow. Example: cProfile. |
| Sampling profiler | Takes quick snapshots many times per second. Not exact for every call, but very light. TachyonPulse uses this. |
| Stack (call stack) | The chain of functions running right now. If main() calls handle() and handle() calls load_json(), the stack is main > handle > load_json. |
| Sample | One snapshot of the stack at one moment. |
| Folded stack | A short text line for a stack and how many times we saw it, like `main;handle;load_json 42`. |
| Flamegraph | A chart made of bars. The wider a bar, the more time that function used. |
| Tachyon | The new sampling profiler built into Python 3.15. Its module name is `profiling.sampling`. |
| asyncio / event loop | Python's way of doing many tasks at once in one thread by switching between them. The event loop is the "manager" that does the switching. |
| Blocking the event loop | When one task does slow work without letting others run. Everything else waits. This is a common reason for slow FastAPI apps. |
| Overhead | How much our tool slows down the app it is watching. Our goal is under 2%. |
| Commit | A saved snapshot of the code in Git, with a message. |

## The big parts of the project

The project has four main parts (modules). Each one does one job:

1. **Sampler engine:** attaches to the app's PID and collects stack snapshots using Tachyon.
2. **Event-loop blocker detector:** finds async tasks that hold the event loop for too long (for example more than 20 ms).
3. **Flamegraph and diff compiler:** adds up all snapshots into folded stacks and compares two profiles (before and after a code change) to find what got slower.
4. **Live dashboard:** a React web page that shows flamegraphs, updated every 2 seconds over WebSockets.

Extra parts: a **target app** (a FastAPI app with deliberate slow spots, so we have something to test on), a **SQLite database** to save profiles, and **tests** with pytest.

How data flows: **running app → Tachyon samples → folded stacks file → our Python code (parse, save in SQLite, compare) → FastAPI server → React dashboard in the browser.**

## Tools I use and why

| Tool | Why I chose it |
|---|---|
| Python 3.15 | It is the first Python with the Tachyon profiler built in. |
| profiling.sampling (Tachyon) | Does the hard job of reading another program's memory safely. I build on top of it instead of rewriting it. |
| argparse | Built into Python. Makes command-line tools with options like `-d 10`. |
| subprocess | Built into Python. Lets my code start another program (here, Tachyon). |
| pytest | Simple, popular testing tool for Python. |
| Git and GitHub | Saves every version of my code and shows my daily progress to Infotact. |
| FastAPI | Makes the server (REST API) that gives data to the web page. |
| SQLite | A database in one file. Built into Python, nothing to install. |
| React and d3-flame-graph | React makes the web page. d3-flame-graph draws the flamegraph. |

# Part B: Day-by-day diary

## Day 1: 10 Dec 2026, project setup

### What I did

- Created the GitHub repository `tachyonpulse`.
- Made the folder structure: `tachyonpulse/` (my profiler code), `target_app/` (the app to test on), `dashboard/` (web page, later), `docs/` (documents) and `tests/`.
- Wrote a README that explains the goal, folders and the 4-week plan.
- Wrote the first version of `cli.py`: a small command `tachyonpulse attach <PID>` that starts Tachyon on a running app.
- Wrote one test for it.

### How I did it

- Empty folders are not saved by Git, so I put a small empty file called `.gitkeep` inside them.
- `pyproject.toml` stores the project name, version and the rule "needs Python 3.15 or newer".
- `__main__.py` lets me run the tool as `python -m tachyonpulse`.

### Why (the logic)

- Setting up the structure on day 1 means every later feature has a clear place to go.
- A good README helps the reviewer understand the project in one minute.

> In the viva I can say: "On day 1 I set up the repository, the folder structure, a README with the plan, and the first attach command with a test."

## Day 2: 11 Dec 2026, checking Tachyon and improving the attach command

### What I did

1. Read the official Python 3.15 documentation for `profiling.sampling` to check which options really exist.
2. Checked my computer setup (Python version, Git settings).
3. Improved `cli.py` so it saves results as **folded stacks** in a file.
4. Added an `--async-aware` option for asyncio apps.
5. Added input checks (Python version, PID and duration must be positive).
6. Wrote 6 tests. All pass.
7. Started this report and a daily progress log (`docs/PROGRESS.md`).
8. Saved the work to GitHub. Both days now show on the Infotact dashboard.

### What I learned from the official documentation

- Tachyon has 4 commands: `run` (start a script and profile it), `attach` (connect to a running app by PID), `dump` (take one single snapshot) and `replay` (convert a saved profile to another format).
- Useful options: `-d` (how many seconds to record), `-r` (how many snapshots per second, default 1,000), `-o` (output file), `--collapsed` (folded stacks), `--flamegraph` (HTML picture), `--async-aware` (show async tasks properly).
- The documentation says **attaching on Windows needs Administrator rights**, because reading another program's memory is a protected action. (On 14 Dec I found that for my own programs a normal terminal also works.)
- **Both programs must use the same Python version** (both 3.15). So my test app must also run on Python 3.15.
- `--async-aware` cannot be used together with `--all-threads`. So if I want both a thread view and an async view, I need two separate recordings.
- The `--live` mode does not work on Windows. That is fine, because my own web dashboard will do the live view.

### How the new cli.py works (step by step)

The idea is simple: my program builds a command and asks Tachyon to run it.

1. The user types: `python -m tachyonpulse attach 4521 -d 10 -o stacks.txt`
2. `argparse` reads this and gives me: pid = 4521, duration = 10, output = stacks.txt.
3. My code checks: is Python 3.15 or newer? Are the PID and duration positive numbers? If not, it shows a clear error and stops.
4. The function `build_attach_command()` builds this list: `python -m profiling.sampling attach --collapsed -d 10 -o stacks.txt 4521`
5. `subprocess.run()` starts that command. Tachyon records for 10 seconds and writes the folded stacks into `stacks.txt`.

```
def build_attach_command(pid, duration, output, async_aware=False):
    cmd = [sys.executable, "-m", "profiling.sampling", "attach",
           "--collapsed", "-d", str(duration), "-o", output]
    if async_aware:
        cmd.append("--async-aware")
    cmd.append(str(pid))
    return cmd
```

Line by line:

- `sys.executable` is the path of the Python I am running, so Tachyon runs with the same Python version.
- `--collapsed` asks for folded stacks, the format all my other modules will read.
- `-d` is the number of seconds to record.
- `-o` is the file to save to.
- `--async-aware` is added only if the user asks for it.
- The PID goes at the end, because that is how Tachyon expects it.

### Why (the logic)

- **Why a wrapper and not my own profiler?** Reading another program's memory is very hard and risky. Python 3.15 already does it safely. My job is everything on top: saving, comparing, finding blockers and showing it nicely.
- **Why folded stacks?** One simple text line per stack, like `main;handle;load_json 42`. It is easy to read, easy to add up, and flamegraph tools understand it. So all my modules use it to pass data to each other.
- **Why check the Python version?** Tachyon only exists in Python 3.15. A clear message is better than a confusing crash.
- **Why a separate `build_attach_command()` function?** So I can test that the command is correct without actually attaching to a real app.

### How I tested it

- I used **pytest**. There are 6 tests:
  - the command has the right parts in the right order;
  - `--async-aware` appears only when asked;
  - `main()` really calls Tachyon (I replaced `subprocess.run` with a fake one so nothing real starts);
  - a PID of 0 or a negative duration is rejected;
  - Python 3.14 is rejected.
- I used pytest's **monkeypatch** to swap real things (like the Python version or `subprocess.run`) with fake ones during a test. This keeps tests fast and safe and lets them run on any computer.
- Result: **6 passed**.

### Problems I faced and how I fixed them

| Problem | Cause | Fix |
|---|---|---|
| `import profiling.sampling` failed | My laptop has Python 3.14. Tachyon is only in 3.15. | Plan: install Python 3.15 using `uv`. For now the tests use fakes, so they still run. |
| `git push` was rejected | My day-1 commit was on GitHub but not on this laptop, so Git did not want to overwrite it. | I put today's work on top of the day-1 commit instead of replacing it. History stays honest and both days show. |
| `git push` said "Everything up-to-date" | I ran `git push` but skipped `git commit`, so there was nothing new to send. | Ran `git commit`, then `git push`. |

### Result

GitHub and the Infotact dashboard show 2 valid commits: 10 Dec and 11 Dec.

> In the viva I can say: "On day 2 I checked the official Python 3.15 docs, upgraded my attach command to save folded stacks with an async option and input checks, and wrote 6 pytest tests using monkeypatch so they run without a real target."

## 14 Dec 2026, from one command to a working tool

There was no work on 12 and 13 Dec. On this day I finished building the rest of the Week 1 and Week 2 plan.

### What I did

1. Installed Python 3.15 and did the first **real attach** to a running program. It worked.
2. Built a **target app** with deliberate bugs, so I have something to test on.
3. Built the **sampler**, the **folded-stack reader** and the **blocker detector**.
4. Saved results in a **SQLite database**.
5. Built a **FastAPI server** and a **React dashboard** with a flamegraph.
6. Proved that the tool finds a hidden 50 ms `time.sleep()` without changing the app.
7. Wrote a benchmark for the 2% goal. The result is not clear yet.

### The whole flow in one line

**Enter a PID → Tachyon takes about 1,000 snapshots a second → my code counts them and looks for blocks → saves in SQLite → the dashboard draws the flamegraph.**

### What each file does

| File | Its one job |
|---|---|
| `target_app/app.py` | The "patient". A small FastAPI app with bugs on purpose. |
| `sampler.py` | Starts Tachyon on a PID and reads what it wrote. |
| `folded.py` | Counts the stacks, finds the busiest functions, builds the flamegraph data. |
| `blocker.py` | Finds code that freezes the event loop for too long. |
| `storage.py` | Saves and loads profiles in SQLite. |
| `recorder.py` | Joins the steps: record, analyse, save. |
| `server.py` | The REST API used by the web page. |
| `cli.py` | The commands: attach, record, top, blockers, serve. |
| `dashboard/` | The web page. |

### The bugs inside the target app

| Address | The bug |
|---|---|
| `/fast` | No bug. It waits correctly with `await asyncio.sleep()`. |
| `/blocking` | Uses `time.sleep(0.05)`, so the whole app freezes for 50 ms. |
| `/cpu` | Does a heavy calculation on the event loop. |
| `/json-heavy` | Reads a big JSON text, hidden inside three async functions. |
| `/leak` | Keeps 1 MB of memory on every call and never frees it. |

The target app does not know about TachyonPulse. It has no line of my profiler in it.

### How the blocker detector works (most important part)

Think of one cashier in a shop. The cashier is the **event loop**, and the customers are the async tasks. If one customer talks for a long time, everyone else waits.

1. asyncio runs every piece of work through one function called `Handle._run`.
2. So in each snapshot I check: is `Handle._run` in the stack? If yes, the event loop is busy.
3. Then I look below it for **my app's own function**, and skip library code.
4. If the same function is there in snapshot after snapshot, the loop was stuck on it for all that time.
5. Last snapshot time minus first snapshot time = how long it was blocked.
6. If that is more than 20 ms, I report it with the file, the line number and the code.

```
if run and run[-1][0] - run[0][0] > threshold_ms:
    blocks.append(_describe(run))
```

`run` is the list of snapshots in a row with the same function. `run[0][0]` is the time of the first one and `run[-1][0]` is the time of the last one.

> In the viva I can say: "All asyncio work runs through Handle._run. If the same coroutine stays under it in snapshot after snapshot, the event loop is blocked, and the time between the first and last snapshot is the length of the block."

### Why (the logic)

- **Why the Gecko format for blockers?** Folded stacks only say "seen 50 times". They do not say if it was 50 ms in one go or 50 separate moments. Gecko keeps the time of each snapshot, so I can measure the length.
- **Why two views?** Tachyon cannot show all threads and async chains in one recording. So the **threads** view finds blockers, and the **async** view shows which async function called which.
- **Why SQLite?** It is one file, it comes with Python, and one user on one laptop does not need a big database server.
- **Why two tables?** One profile can have many blockers. So `profiles` has one row per recording, and `blockers` has many rows that point to it with `profile_id`.
- **Why is the recording endpoint `def` and not `async def`?** Recording takes some seconds. In an `async def` it would block my own server: the same bug my tool looks for! FastAPI runs a normal `def` in a separate thread.
- **Why does the server only work on my own computer?** It can look inside other programs. That would be dangerous if anyone on the network could use it.

### How I tested it

- **34 tests** pass with pytest.
- The best one is a real test: it starts a small program with a hidden 50 ms sleep, attaches to it, and checks that the correct line is found.
- I used the dashboard in the browser: recorded both views, zoomed in the flamegraph and tried a wrong PID. It shows a clear error.

### Result 1: finding the hidden 50 ms sleep. Passed.

The tool found 5 blocks, each **47.1 to 49.0 ms**, all at `app.py` line 62, `time.sleep(0.05)`. It is a little under 50 because I only look once every millisecond.

### Result 2: less than 2% slower. Not proven yet.

I measured requests per second with and without the profiler. I also added a **control**: two rounds that both have no profiler. They should be equal.

| Round | Average drop |
|---|---|
| Control (no profiler at all) | 3.4% |
| With profiler, 1,000 snapshots a second | 3.1% |
| With profiler, 200 snapshots a second | 2.9% |

Even with no profiler the speed changed by 3.4%. So this is noise from my laptop. It was on battery and other programs were running. I must repeat the test plugged in, with other programs closed.

> In the viva I can say: "My first benchmark was not clear. The control, with no profiler at all, changed as much as the test with the profiler. So I did not claim the 2% goal. I repeat it in better conditions until the control is near zero."

### Problems I faced and how I fixed them

| Problem | Cause | Fix |
|---|---|---|
| Folded stacks could not tell me how long a block was | They only keep counts, not times | Used the Gecko format, which keeps the time of each snapshot |
| The async flamegraph would have one bar for every request | asyncio names tasks Task-1, Task-2 and so on | Joined all automatic names into one bar called `<task>` |
| The dashboard did not build | The flamegraph package hides its CSS file and is a default import | Imported the CSS by its path and fixed the import |
| The web page file would be missing on GitHub | `.gitignore` had a rule to ignore every `.html` file | Added an exception for `dashboard/index.html` |
| The benchmark gave a different answer every time | Laptop on battery, other programs running | Added a control round, so I can see the noise |

### What is still weak (be honest if asked)

- Two blocks of the same function very close together can be counted as one longer block.
- A thread that is only sleeping also gets a wide bar, because I measure real time and not CPU time.
- The project plan also names `sys.monitoring` for the detector. I use snapshots from outside, because that needs no change in the target. `sys.monitoring` is still to do.

# Part C: Viva questions and answers

**1. What is TachyonPulse?**
A tool that connects to a running Python app by its PID and shows where time is spent, using Python 3.15's built-in sampling profiler, without changing or restarting the app.

**2. What is the difference between sampling and tracing?**
Tracing records every function call, so it is exact but slow. Sampling takes quick snapshots many times per second, so it is light and safe for live apps.

**3. Why is sampling fast?**
It does not run extra code on every function call. It just looks at the stack from outside about 1,000 times a second.

**4. What is a PID?**
A number the operating system gives every running program, like a roll number. We use it to tell Tachyon which app to watch.

**5. What is a folded stack?**
One line of text showing a chain of functions and how many times we saw it, for example `main;handle;load_json 42`.

**6. What is a flamegraph?**
A chart of bars stacked on each other. Each bar is a function. The wider the bar, the more time it used.

**7. Why do you need Administrator rights on Windows?**
Tachyon reads another program's memory, which Windows protects. On my laptop a normal terminal was enough for an app I started myself. For apps of other users or services, I need an Administrator terminal.

**8. Why must both apps use Python 3.15?**
Tachyon reads Python's internal memory layout, which changes between versions. The docs say the profiler and the target must use the same minor version.

**9. What does `--async-aware` do?**
It rebuilds the stack across `await` points so we can see which async task is running, not just the low-level event loop code.

**10. Why did you write a wrapper instead of your own profiler?**
Reading another program's memory safely is very hard, and Python 3.15 already does it. I add value on top: saving, comparing, detecting blockers and showing a dashboard.

**11. What does `subprocess.run()` do?**
It starts another program from my Python code and waits for it to finish.

**12. What is monkeypatch in pytest?**
A way to temporarily replace something (like a function or a value) with a fake during a test, so the test is fast and safe.

**13. Why should you not use `time.sleep()` inside an `async def`?**
It blocks the whole event loop, so no other task can run while it sleeps. You should use `await asyncio.sleep()` instead.

**14. What is overhead and what is your target?**
How much the profiler slows down the app. My target is less than 2% drop in requests per second. My first benchmark could not prove it, because the noise on my laptop was as big as the effect.

**15. Why do you commit every day?**
Infotact checks daily commits, and small daily commits also keep the project working step by step and show real progress.

**16. How do you find the code that blocks the event loop?**
All asyncio work runs through `Handle._run`. If the same coroutine is under it in snapshot after snapshot, it is blocking. The time from the first to the last snapshot is the length of the block.

**17. How do you know the target app was not changed?**
It has no import or line from TachyonPulse. I only give the PID to my tool, and Tachyon reads the memory from outside.

**18. What is the difference between self time and total time?**
Self time is when the function itself was running. Total time also includes the functions it called.

**19. What tables are in your database?**
`profiles` (one row for each recording) and `blockers` (one row for each block found). `profile_id` connects them. This is a one-to-many relation.

**20. How do the frontend and backend talk to each other?**
With a REST API that sends JSON. `POST /api/profiles` makes a recording, `GET /api/profiles` gives the list, and `GET /api/profiles/{id}` gives one profile with its flamegraph data.

**21. What happens if the PID is wrong?**
Tachyon fails, my sampler raises a `SamplerError`, the server answers with code 422, and the page shows the message.

**22. What is a control in a benchmark?**
A round where nothing is changed. If the control also moves, that movement is noise.

**23. Did you reach the 2% overhead goal?**
Not proven yet. In my first run the noise was about 3%, even without the profiler. I need to repeat it in quieter conditions. (Update this answer after the next run.)

# Current status

| Part | Status |
|---|---|
| Week 1: attach command, target app | Done |
| Week 2: async view, flamegraph dashboard | Done |
| Blocker detector, SQLite storage, FastAPI server | Done |
| Mid review check 1: find the hidden 50 ms sleep | Passed |
| Mid review check 2: overhead under 2% | Benchmark ready, result not clear yet |
| Week 3: compare two profiles, live streaming | To do |
| Week 4: hung-process dumps, search, HTML report, sys.monitoring | To do |
| Final: Docker, report, slides, demo | To do |
