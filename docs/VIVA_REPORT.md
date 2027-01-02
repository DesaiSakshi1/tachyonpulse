# TachyonPulse: My Project Journal and Viva Guide

**Name:** Sakshi Santosh Desai

**Internship:** Infotact Solutions, Python Development (10 Dec 2026 to 10 Jan 2027)

**Project:** TachyonPulse, a zero-overhead profiler for live Python apps

**Last updated:** 2 Jan 2027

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

It does not change the app's code and does not restart it. My goal is to slow it down by less than 2%. In light mode this is met on Windows (0.5%), but not yet on Linux (2.4%). See 26 Dec.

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

## 14 Dec 2026 (evening), a new look for the web page

### What I did

1. Redesigned the whole web page: dark colours, one blue colour for actions, and a code-style font for numbers.
2. Put the three input fields in one **New recording** card, with a live countdown and a progress bar.
3. Each saved profile is now a card with a coloured badge. I can **search** and **delete** profiles.
4. Added a start page that explains the 3 steps to a new user.
5. Results now start with three summary cards, then a **timeline of blocks**, then the blocker table, then the flamegraph.
6. Added loading placeholders, clear error messages and keyboard control.

### How to read the timeline

Each spike is one time when the event loop was stuck. Left to right is the time in the recording. A taller and wider spike means a longer block. So one look answers "when did it happen, and how bad was it?"

### Why (the logic)

- **Why red, amber and green?** Red is 100 ms or more, because Python's own asyncio calls that slow in debug mode. Amber is 40 to 100 ms and green is under 40 ms. I chose the 40 ms limit myself.
- **Why also write High, Medium and Low?** Some people cannot see the difference between red and green.
- **Why does the page not show "blocked threads"?** My detector does not save the thread of each block. I show the number of blocks, because a thread count would be a guess.
- **Why does delete ask first?** A deleted recording cannot come back.
- **Did the profiler change?** No. I only added one new API route for delete, and the longest block to the saved list.

### How I tested it

- A test that deletes one profile and checks that only its blocks are removed. I wrote it before the code and saw it fail first.
- 35 Python tests and 3 JavaScript tests pass.
- In the browser I made real recordings in both modes, and tried a wrong PID, search, delete, zoom, keyboard keys, a stopped server and phone, small and laptop window sizes. I used a copy of the database, so my real recordings were safe.

### Problems I faced and how I fixed them

| Problem | Reason | Fix |
|---|---|---|
| The red bars were hidden | The flamegraph had its own small scroll area and blockers are at the bottom | Show the full flamegraph |
| The flamegraph looked empty for a moment | It animated its first drawing | Draw at once, animate only the zoom |
| Keyboard users lost their place after delete | The button with the focus was gone | Move the focus to the list title |

## 14 Dec 2026 (night), a one-page website

### What I did

1. Made a one-page website that explains TachyonPulse to a visitor. It is in the `site/` folder.
2. Chose the look from three options. I picked **Console**: dark grey, thin lines and one amber button.
3. Recorded the demo app before and after fixing one line, to show a real result on the page.

### What is on the page

| Part | What the visitor sees |
|---|---|
| Top | The promise "Find the line that froze your app" and a real recording |
| 1. Give it a process ID | The command and its real output |
| 2. Read the worst line first | The table of blocking lines |
| 3. Follow the calls down to it | Two graphs, for threads and for async tasks |
| 4. Fix it and record again | Before: longest block 49.5 ms. After: 0 blocks |
| What it needs | Python 3.15, permission, Node.js, and what is not proven yet |
| End | Two commands to try it, and a GitHub button |

### The before and after test

- Before: line 62 was `time.sleep(0.05)`. TachyonPulse found 4 blocks, the longest 49.5 ms.
- After: line 62 was `await asyncio.sleep(0.05)`. TachyonPulse found no blocks.
- Both waits are 50 ms. The first one stops everybody. The second one lets other work continue.
- I changed the line in a temporary copy. The demo app in the project still has its bug, because I need it.

### Why (the logic)

- **Plain HTML and CSS, not React.** The page only shows text and pictures, so it needs no build step.
- **Real pictures only.** Every picture comes from my own dashboard. Nothing is drawn or made up.
- **Honest claims.** The page does not say "under 2% overhead", because I have not proven it.
- **Not online.** I open the file on my laptop. I will publish it only if Infotact allows it.

### How I tested it

- The Hallmark checker found 0 failures at the end. It checks contrast, sizes, word count and phone layout.
- I checked the page in Chrome at widths from 320 to 1920 pixels. It never scrolls sideways.
- The graph buttons work with the mouse and the arrow keys. Without JavaScript, both graphs still show.

### Problems I faced and how I fixed them

| Problem | Fix |
|---|---|
| The top picture was too small to read on a phone | Phones get a separate picture made at phone size |
| One screen had too many words | Shortened the text |
| The menu was 2 pixels too wide on a phone | Made the gap smaller |

> **In the viva I can say:** "I made a small website for the project with real results only. It shows one line of code before and after the fix: four blocks before, none after. It also shows honestly what the tool costs."

## 19 Dec 2026, comparing two recordings, and what class 5 taught

**What I built today**

1. **Compare two recordings.** Before, I could only look at one recording at a time. Now I can pick an older
   recording and see what changed. Example: I record the app, fix a line, record again, and compare.
   - New file `tachyonpulse/diff.py` with three small functions.
   - New command: `python -m tachyonpulse diff 3 4` prints a table, biggest change first.
   - New API route: `GET /api/diff?before=3&after=4`.
   - In the dashboard, every recording now has a box "Compare with an older recording". It opens a page with a
     table (before %, after %, change) and a flame graph where red bars take more of the time and green bars less.

2. **Two database fixes from class 5 (SQL day).**
   - An **index** on `blockers(profile_id)`. Every profile page asks "give me the blockers of profile 4". Without
     an index, SQLite reads every row of the table. With the index it jumps straight to the right rows, like the
     index at the back of a book. A test checks that SQLite really uses it (`EXPLAIN QUERY PLAN`).
   - **Foreign keys switched on.** My `blockers` table already said `REFERENCES profiles(id)`, but SQLite ignores
     that unless you run `PRAGMA foreign_keys = ON` on every connection. Now a blocker for a profile that does not
     exist is refused. A test checks that too.

3. **Papers for the portal and the review**: `docs/WEEKLY.md` (week 1 and week 2 write-ups to paste into the
   portal) and `docs/DEMO.md` (a 5-minute script for sharing my screen at the review).

**How the comparison works, in simple words**

I do not compare seconds, I compare **shares**. If a function was running in 30 of 100 samples, its share is
30%. A 5-second recording and a 10-second recording have different counts, but shares can still be compared.
`change = share after - share before`. A positive change means the function now takes more of the time.

**A bug I found by looking at the screen**

The first time I opened the compare page, every bar in the flame graph was red. The reason: the first level of the
tree is the thread id, like `tid:12300`. Thread ids are new every time the app starts, so the "before" recording
never had a `tid:12300`, and every path looked new. Fix: match a thread by the first function it runs, not by its
id. I wrote a test for this first, saw it fail, then fixed the code and saw it pass. Now only the event loop path is
red, which is correct.

**Something surprising**

After fixing the blocking sleep, the function `IocpProactor._poll` got +2.1 points. That looks bad but it is good
news: `_poll` is where the event loop **waits** for work. When nothing blocks it, it waits more. In thread mode,
waiting counts as time. I wrote this on the page so nobody misreads it.

**What the class said that matters for my project** (session 5, 18 Dec)

- Commit every day. The portal has 20 commit slots, one per day. Small real work each day, not one big dump.
- You need 10 commits to be allowed into the mid review. The mid review is expected this week or next. The
  final review for month 1 is expected around 28 or 29 Dec, after 12 sessions.
- At the review you share your screen for 4 to 5 minutes, explain, and they check the work.
- Week 1 commits must be inside the week 1 dates. Late work is not accepted. If the portal does not count
  something, message the admin of the Python development WhatsApp group.
- Use AI to help, but understand every part. The trainer said concepts matter more than code.

**Results today**: 45 Python tests and 4 dashboard tests pass. Linter clean. Build works.

## 19 Dec 2026 (later), applying classes 3 and 4

I went back to the recordings of class 3 (clean code, 14 Dec) and class 4 (Git and CI, 15 Dec) and checked my
project against every rule.

**Class 3: clean code**

- **PEP 8 with a tool.** The trainer named black, flake8 and ruff. I use **ruff**, which does both jobs: `ruff check`
  finds style problems and common bugs, `ruff format` lays out every file the same way. It found 9 problems. The
  real ones: a `lambda` saved in a variable (PEP 8 says use `def`), and two `zip()` calls without `strict=True`.
  With `strict=True`, if Tachyon ever gives two lists of different lengths, the code stops with an error instead of
  quietly dropping data.
- **No magic numbers.** The 20 ms blocker limit was typed in four files. Now it is one named constant,
  `DEFAULT_THRESHOLD_MS` in `blocker.py`, and the other files use it. Same for the sample rate (`SAMPLE_RATE_HZ`),
  the table size (`TOP_LIMIT`), the default recording time and the port. If I change the limit, I change one line.
- **Type hints** on every function in the package. Two short names explain the data: `Timeline` (samples per thread
  with their time) and `Stacks` (how many times each stack was seen). `Frame` is now a typed `NamedTuple`.
- **Naming** was already fine: snake_case for functions and variables, PascalCase for classes, UPPER_CASE for
  constants.
- **Error handling.** Expected errors become clear messages: a wrong PID gives "Could not record PID ..." in the
  terminal and a 422 answer in the API. Unexpected errors never show a traceback to the user: FastAPI answers
  "Internal Server Error" and the full traceback goes to the server log, which is what the trainer said to do.

**Class 4: Git and CI**

- **CI (continuous integration).** New file `.github/workflows/ci.yml`. On every push GitHub Actions runs ruff, all
  Python tests (also the real attach test) and the dashboard lint, tests and build. If something breaks, GitHub shows
  a red cross on the commit.
- **Commits.** 20 commits a month, about 5 a week, each one counted for me alone. Small real work every day.
- **Branches and pull requests** are for teams. I work alone, so I commit to `main`, but the CI checks every push
  the same way it would check a pull request.

**Results**: ruff finds 0 problems, 45 Python tests and 4 dashboard tests pass, dashboard lint clean.

## 19 Dec 2026 (night), a professional process

**Which software model do I use?** Incremental delivery, with the V-model inside each increment
(see `docs/PROCESS.md`).
- **Incremental:** every week adds one working piece, and the tool always works. That matches the internship:
  a commit every day and demos at two reviews.
- **V-model inside:** before I write code I decide how it will be checked. Requirement goes with an acceptance
  test, design with an integration test, code with a unit test.
- **Risk first (from the spiral model):** the riskiest thing is done first. On day 1 I checked that Tachyon can
  attach on Windows before building anything else.
- **Why not waterfall:** waterfall tests only at the end. Tachyon is new, and two surprises happened (no async plus
  all-threads together, folded stacks lose time). With increments each surprise changed one week, not the project.

**Traceability table.** Every requirement from the official document has an ID (R1 to R13), the file that does
it, the test that proves it, and its status. It shows at a glance what is done and what is left.

**Definition of done.** Eight checks, from tests and coverage to a browser check at phone size and green CI.

**New quality gate:** CI now fails if tests cover less than 90% of the code. Today: 93%.

**UX audit.** I checked the dashboard with a UX checklist plugin and real screenshots at 1280 px and 375 px.
No horizontal scrolling, focus outlines are visible, motion stops when the user asks for less motion, and delete
asks first and names the recording. One rule failed: the form only showed the browser's own popup when you pressed
the button. Now each field shows a clear message under it when you leave it ("Record for 1 to 60 seconds"), and
the message goes away while you type. A test checks every message.

## 20 Dec 2026, the live view

**What it does.** Enter a PID and press **Watch live**. Every 2 seconds the dashboard shows what the app did in the
last 2 seconds: a flamegraph, the busiest functions, and a running total. It runs until you press Stop.

**How it works, step by step.**
1. The browser opens a **WebSocket**: one connection that stays open, so the server can send whenever it has news.
   Normal HTTP is "ask, get one answer"; a WebSocket is "keep talking".
2. The server records 2 seconds with Tachyon, turns it into a flamegraph tree (`live.py`), and sends it.
3. It repeats until the browser leaves or the app exits. Then it sends a clear message and stops.

**Three professional details.**
- **The server stays responsive.** Tachyon runs in a worker thread (`asyncio.to_thread`), so the server can still
  answer other requests while it waits. Otherwise the tool would block its own event loop, the exact bug it finds.
- **Only pages from this computer may connect.** Browsers do not apply CORS to WebSockets, so any website could open
  one. The server checks the Origin header and refuses other sites with code 1008 (policy violation).
- **Recording stops when the browser leaves.** A test proves it: the fake recorder never runs out, the client leaves,
  and the test only finishes because the server stopped.

**Tested before coding.** I wrote 7 tests first and watched them fail, then wrote the code. One test attaches to a
real process. Then I tried it in a real browser and found a bug the tests missed: uvicorn needs the `websockets`
package for WebSockets, and without it the browser got "404". Now it is a dependency. Lesson: unit tests use a test
client that skips the real network, so a real check is still needed.

## 20 Dec 2026 (night), a new workspace for the dashboard

**Why.** I studied how real profilers work (Datadog, Sentry, Grafana Pyroscope, Google Cloud Profiler, py-spy). They
do not start with big number cards. They put the answer and the evidence on one screen. The design and code here are
my own; I only learned which features matter.

**What changed for the user.**

| Before | Now |
|---|---|
| Find the PID by hand and type it | Pick the app by name from a list of running Python apps |
| Four number cards | One sentence: "The event loop was blocked for 1.37 s of 5 s, 39 times, by 3 lines of code" |
| Flamegraph full of framework rows | "Only my code" and "Hide waiting" show the slow function at once |
| No search | Search a function or file and see its share of the time |
| Only the line number of a blocker | The source code around the line, with the line marked |
| Live view shows only the newest window | A strip of the last 2 minutes. Click an older window to pause on it |

**How the new parts work.**
- **App list** (`processes.py`): the `psutil` library lists the programs. I show only the program's name, never its
  arguments, because people sometimes put passwords there.
- **Your code or library code** (`sources.py`): a file inside `site-packages` is a library, a file inside Python's own
  folder is Python, everything else is yours.
- **Only my code** (`profile.js`): library bars are taken out, and their time goes to your function that called them.
  So no time is lost.
- **Hide waiting**: an event loop with nothing to do sits in a "wait" function. That time is taken out, so the bars show
  only work.

**A mistake I found by measuring.** My first app list read every detail of about 300 programs every 5 seconds. One
request took 1 second of CPU. A profiler must be light, so now it reads only the name first, and the details only for
Python programs. The time went from about 1 second to about 0.01 second.

**Another mistake, found by looking.** In Compare, more waiting was painted red, as if it were worse. But more waiting
means the event loop is free, which is good. Now it has no warning colour, and the sentence says "spent more of its
time free".

**How I tested it.** 74 Python tests (94% coverage) and 14 dashboard tests. Then a script used the page in real Chrome
like a person: record, search, filter, open details, delete, pause live, use only the keyboard, a wrong PID, and a
recording that does not exist. Sizes: 375, 1280 and 1440 pixels, light and dark.

## 20 Dec 2026 (late night), the hologram look

**What changed.** The dashboard now looks like a projected hologram, but every shape still shows real data.
- **Flamegraph in 3D.** The bars are glass plates that float above a grid. Drag to turn them, click to zoom, and
  **Reset view** puts everything back.
- **Target lock.** Brackets snap onto the bar under the mouse and show its name and share of the time. The plus-shaped
  mouse pointer is called a **crosshair**. It means "point at an exact place".
- **Dot timeline.** Each light is one block. Further right is later, higher is longer.
- **Live area graph.** It shows how busy the event loop was over the last 2 minutes.
- **Core on the start page.** The last recording with blocks, drawn as rings. It is the same flamegraph bent into a
  circle: each ring is one level of calls.

**How it works.** The flamegraph is still drawn by d3-flame-graph, as the project asks. Around it, `Hologram.jsx` turns
the whole plane with CSS 3D transforms (`perspective`, `rotateX`, `rotateY`). No 3D library is needed. The thickness
comes from four live copies of the drawing placed behind it.

**What I was careful about.** A drag must not count as a click. Text stays readable, because the graph rests almost
flat. People who turn off animations in Windows get no moving parts. The Functions table shows the same data without 3D.
There is only a dark theme now, because a hologram is made of light.

## 23 Dec 2026, the last three big features

**1. HTML report** (since 27 Dec also as a PDF). Press **Download report** and one file is saved. Anyone can open it in a browser, without installing
TachyonPulse. Every name from the app is escaped, so code text can never run as a script in the report.

**2. Snapshot of a frozen app.** Imagine an app that stops answering completely.
- The tool asks the app's health page "are you there?" every 2 seconds.
- No answer in 2 seconds means it is frozen. The tool then saves the line where every thread and task is stuck.
- One freeze gives one snapshot. When the app answers again, the page says so.
- To test it, the demo app has `/hang`. It waits for a lock that nobody gives back, a common real bug.

**3. Exact blocker detector.** The normal detector takes about 1000 pictures a second and estimates. The exact one
measures with a stopwatch.
- `sys.remote_exec` asks the running app to run my small file, the **probe**.
- The probe uses `sys.monitoring`: Python tells it when a coroutine starts, pauses and ends.
- The time between is how long it held the event loop. Over 20 ms is a block.
- After the recording the probe removes itself.

| | Samples (default) | Exact |
|---|---|---|
| Where it works | Outside the app | Inside the app |
| The 50 ms sleep measured as | 33.9 to 63.3 ms | 50.1 to 51.1 ms |
| Changes the app | No | A little, while recording |

**Why keep both?** On a live app, not touching it is safest. Exact is for when I need the true number.

**Mistakes I found and fixed.**
- My `/hang` page did not hang at first: the lock was free, so the first call took it. Now it is already taken.
- The exact detector first blamed the waiting coroutine too. Now only the one that really blocks is blamed.
- In the browser one request failed with error 500. Two requests were adding the same database column at the same moment.
  I wrote a test that failed, then fixed it with a lock (`BEGIN IMMEDIATE`).

**How I tested it.** 111 Python tests and 16 dashboard tests, with real running apps, then every page in Chrome.

## 24 Dec 2026, Docker

**What it does.** One command, `docker compose up --build`, starts everything. Only Docker must be installed, not Python
or Node.js.

**Key words.**
- **Image:** a packed box with the program and everything it needs.
- **Container:** a running copy of an image, kept separate from the rest of the computer.
- **Docker Compose:** a file that says which containers to start together.

**The difficult part.** Containers are kept apart, but a profiler must look into another program. So I share only what is
needed:

| What is shared | Why |
|---|---|
| The app's process list | So the profiler can find the app by its PID |
| The app's network | So the health check can reach the app |
| The permission `SYS_PTRACE` | Linux needs it before one program may read another |
| The `/tmp` folder | So the app can open the exact detector's probe file |

**Safety.** The web page is open only on this computer (127.0.0.1), not to the whole network.

**How I tested it.** GitHub builds both containers on Linux on every push. Then it records the demo app with both
detectors, checks that the hidden 50 ms sleep is named, and takes a snapshot. This was also my first test on Linux.

**A mistake I fixed.** One test passed yesterday and failed today with the laptop on battery, because its loop took longer
than the recording. A good test must not depend on how fast the computer is.

## 25 Dec 2026, finishing the website

**What I added.**
- A section that shows a completely frozen app, with a real picture from the dashboard.
- A short list of the other features: live view, compare, exact times and report.
- The Docker command, an icon for the browser tab, and a picture that appears when the link is shared.

**How it goes online.** GitHub Pages is a free service that shows the files of a repository as a website. My workflow file
`pages.yml` uploads the `site/` folder each time it changes. The page is plain HTML and CSS, so it needs no server.

**How I tested it.** In Chrome at four sizes, from phone (375 px) to big screen (1920 px): nothing is cut off, every picture
loads and has a text description. It also works with only the keyboard, and with JavaScript switched off.

**Being honest on the page.** It shows the real cost to the app, also where I missed the goal.

## 26 Dec 2026 (night), the speed test and light mode

**The question.** How much does my tool slow down the app it watches? The goal is less than 2%.

**How I measured it.** My laptop was on battery, so I used GitHub's computers. The demo app was kept fully busy, with and
without my tool. I counted how many requests it answered. I also measured "no tool" twice, to know the normal noise.

**What I found.** At 1000 samples a second the app lost about 10%. That is too much.

**Why.** The profiler is a second program. It wakes up 1000 times a second and uses the same processor as the app.

**What I did.** I added a light mode with 100 samples a second. Before the test I wrote down the rule for passing: the average
loss plus two times the error must be under 2%.

| Light mode | Loss | Goal of 2% |
|---|---|---|
| Windows | 0.5% | Met |
| Linux | 2.4% | Not met |

**The price of light mode.** It still found all 20 hidden sleeps of 50 ms. But it can miss blocks shorter than 40 ms.

> **In the viva I can say:** "I measured the cost of my tool honestly. Normal mode costs about 10% on a fully busy app. So I added a light mode. On Windows it costs 0.5% and meets the 2% goal. On Linux it costs 2.4%, so I still have work to do there."

**A small bug I found.** While recording, my own profiler appeared in the list of apps. I wrote a test that failed, fixed the
code, and the test passed.

## 27 Dec 2026, looking for a cheaper light mode

**The problem.** On Linux, light mode costs 2.4%. The goal is less than 2%.

**Idea 1: 75 samples a second.** My detector reports a block when its samples are more than 20 ms apart. At 100 samples a
second there are 10 ms between samples. At 75 there are 13.3 ms. In both cases every block longer than 40 ms is found, but 75
needs a quarter less work.

**Idea 2: a compact file format.** The profiler can save a small binary file while it records. It is changed into the normal
format after the recording, so there is less work while the app is being watched.

**A fair test.** The first run only chooses the best setting. A second, new run decides if it passes. If I used the same run
for both, a lucky number could win.

> **In the viva I can say:** "I did not change the setting and hope. I had two ideas, tested both on six Linux machines, and used a new run to confirm the winner."

**A small fix.** GitHub sent me an email each time the website could not be published, because GitHub Pages was still off. The
workflow now checks this first and skips publishing.

**The result.** 75 samples a second cost 1.9%, give or take 0.3. With my rule (average plus two standard errors below 2%) this
does not pass. The binary format did not help. So I left light mode as it was, and the Linux goal is still open.

> **In the viva I can say:** "My ideas were tested fairly and they were not good enough. I wrote the real numbers down and did not claim a pass."

## 27 Dec 2026, a professional PDF report and light mode

**The problem.** The download was a dark web page. A company cannot print that and put it in a file.

**How I chose the layout.** I read a performance test report template and a security company's sample report. Both use the same
order: cover, contents, summary for managers, method, findings with ratings, then details. I used that order.

**The second design.** My first version had the right order but looked plain: only lines and tables. A manager looks at the first
page and decides if the rest is worth reading. So I made a new design with one idea: say the result first, prove it after.

**What is in the PDF.**
- A cover. The wave on it is drawn from the real recording. The solid black bar is the longest block.
- A summary on one page: four big numbers, 100 small squares for 100% of the time (black means blocked), the effect on users, the cause, and where to start.
- Each finding has its place, the measured times, a priority, the source code and advice.
- A bar chart of all blocks, a flame graph, and an action plan with empty fields for owner, date and signatures.

**Why it is black and white.** Big offices print in black and white, because colour costs much more. A red label and a green label
then become the same grey. So the report has no colour at all:
- Priority is shown by boxes: three black boxes are High, two are Medium, one is Low. The word is always next to them.
- Bars are solid, striped or empty. The blocking line of code is white text on black.
- There is no grey. A printer makes grey from dots, and that looks dirty. Lines and stripes stay sharp, also in a photocopy.
- I checked it with a picture where every dot is only black or white, like a laser printer makes it. About 5% of a page is ink.

**How it is made.** `report.py` uses **ReportLab**, a Python library that writes PDF files. It builds the document twice: the
first time it learns the page numbers, the second time it can print them in the contents. The look (colours, fonts, tables) is in its
own file, `report_design.py`. The product report uses the same file, so both look the same.

**Safety.** Names and code come from an unknown program. ReportLab reads tags like `<b>` in text, so I escape every name. Very long
names are cut. Letters the PDF font does not have are written as codes.

**Full screen for a meeting.** The Full screen button shows only the graph on the whole screen. No new tab opens. The exit button or the
Esc key brings the normal page back.

**A problem I found while using it.** I typed the PID of a recording from the day before and got "process does not exist". The list
on the left shows old recordings, but it looked like a list of running apps. Now each row says *running* or *closed*, and the error
explains what to do.

**"No blocks" can be false good news.** If nobody uses the app while it is recorded, the slow code never runs, so nothing is found. Before,
the page said "Nothing blocked the event loop". Now it says that the app did almost nothing and asks to record again. An unused
app works only 0.1 to 0.3% of the time, so the limit is 1%.

**Was the code slow, or was the laptop busy?** Programs share the processor. When other programs use it, our code has to wait for its
turn and looks slow, although nothing is wrong with it. I measured this: the same calculation took 27 ms on a quiet laptop and 54 ms when
the laptop was 91% busy. So TachyonPulse now saves how busy the computer was during each recording. From 60% on it shows a warning
on the recording page, on the compare page, in the PDF and in the command line.

**Two graphs for the same data.** The graph with dots on thin lines is called a **lollipop chart**. Some people read a normal bar
graph more easily, so a switch above the graph shows the same blocks as bars, with a scale in milliseconds. The live view has the same
switch. The browser remembers the choice.

**Light mode.** All colours are CSS variables. Light mode only gives them other values, so no component had to change. The choice is
saved in the browser. Text contrast is at least 4.9 to 1. The accessibility rule asks for 4.5.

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
With a REST API that sends JSON. `POST /api/profiles` makes a recording, `GET /api/profiles` gives the list, and `GET /api/profiles/{id}` gives one profile with its flamegraph data, and `DELETE /api/profiles/{id}` removes one.

**21. What happens if the PID is wrong?**
Tachyon fails, my sampler raises a `SamplerError`, the server answers with code 422, and the page shows the message.

**22. What is a control in a benchmark?**
A round where nothing is changed. If the control also moves, that movement is noise.

**23. Did you reach the 2% overhead goal?**
Partly. In light mode the app loses 0.5% on Windows, so the goal is met there. On Linux it loses 2.4%, a little too much. In normal mode a fully busy app loses about 10%.

**24. Why is the delete route safe in the database?**
It removes the blocks and the profile in one transaction. Either both are deleted or nothing is.

**25. How does the countdown work if the server answers only at the end?**
The page knows how many seconds I asked for, so it counts down by itself. After zero it shows "Finding blocks and saving" until the server answers.

**26. What changed between the before and after recordings?**
Only one line. `time.sleep(0.05)` became `await asyncio.sleep(0.05)`. The wait is the same length, but the second one gives control back to the event loop.

**27. Why did the recording find 4 blocks if you made 7 calls?**
I recorded for 5 seconds, and the calls took longer than that. It caught the calls that happened during the recording.


**28. How do you compare two recordings of different lengths?**
I compare shares, not counts. Share = samples where the function was running / all samples x 100. Then change =
share after - share before.

**29. Why did the waiting function get bigger after the fix?**
In thread mode the profiler also counts waiting. Once the blocking sleep was gone, the event loop spent more time
waiting for new work, so its waiting function `_poll` grew. That is a sign of a healthy loop.

**30. Why match threads by their first function?**
Thread ids change each time the app starts. If I matched by id, nothing from the old recording would match.

**31. What is an index and where did you use one?**
An index is a sorted helper structure (SQLite uses a B-tree) that finds rows without reading the whole table. I
put one on `blockers(profile_id)`, because every profile page looks up blockers by that column.

**32. What is a primary key and a foreign key in your database?**
`profiles.id` is the primary key: it names each recording uniquely. `blockers.profile_id` is a foreign key: it
points to the profile the blocker belongs to. That is a one-to-many relation: one profile has many blockers.

**33. Explain ACID with your project.**
Atomicity: saving a profile and its blockers happens in one transaction, all or nothing. Consistency: the foreign
key stops a blocker without a profile. Isolation: SQLite lets one writer at a time, so two saves do not mix.
Durability: after the commit the data is on disk and survives a restart.

**34. Which CRUD operations does your API have?**
Create: `POST /api/profiles`. Read: `GET /api/profiles`, `GET /api/profiles/{id}`, `GET /api/diff`.
Delete: `DELETE /api/profiles/{id}`. There is no Update, because a recording should never change after it is made.

**35. What is PEP 8 and how do you follow it?**
PEP 8 is the official Python style guide. I do not check it by eye: `ruff check` and `ruff format` check every file,
on my laptop and again in CI on every push.

**36. What is a magic number? Show one you removed.**
A number in the code with no name, so the reader does not know why it is there. `threshold_ms=20` was in four files.
Now it is `DEFAULT_THRESHOLD_MS = 20` in one place, with a comment saying why 20.

**37. Why type hints if Python does not check them when it runs?**
They tell the reader, the editor and tools what goes in and what comes out. `find_blockers(timeline: Timeline,
threshold_ms: float) -> list[dict]` explains itself.

**38. How do you handle errors?**
Errors I expect, like a wrong PID, become a short message for the user. Errors I do not expect are not hidden, but the
traceback goes to the server log, not to the user's screen.

**39. What is CI and what does yours do?**
Continuous integration: every push is checked automatically. Mine runs ruff, all Python tests and the dashboard
lint, tests and build on Windows with Python 3.15.

**40. What is the difference between Git and GitHub?**
Git is the tool on my laptop that keeps the history of every change. GitHub is the website that stores a copy of
that history online and runs my CI.

**41. Which software engineering model did you follow?**
Incremental delivery with the V-model inside each increment, and the riskiest work first. Weekly increments
match the plan and the daily commits, and the V-model means every requirement has a test decided before coding.

**42. What is the difference between the waterfall model and the V-model?**
Both go step by step. The V-model pairs every planning step with a testing step (requirement with acceptance
test, design with integration test, code with unit test), so testing is planned from the start, not left to the end.

**43. What is a traceability matrix?**
A table that links each requirement to the code that does it and the test that proves it. Mine is in
`docs/PROCESS.md`.

**44. What is code coverage, and what is yours?**
The share of code lines that the tests run. Mine is 93%, and CI fails below 90%.

**45. What is a WebSocket, and why use it for the live view?**
A connection that stays open in both directions. With normal HTTP the browser must keep asking "anything new?";
with a WebSocket the server sends each 2-second update as soon as it is ready.

**46. Why does the live view run Tachyon in a thread?**
Recording takes 2 seconds. Run directly, it would block the server's event loop and nothing else could be answered.
`asyncio.to_thread` runs it in a worker thread, and the loop keeps serving.

**47. How did you protect the WebSocket?**
The server only listens on 127.0.0.1, checks the Host header, and checks the Origin header so a page from another
website cannot open a stream. Bad input (PID 0, unknown mode) is refused with code 1008.

**48. How does the tool know which code is mine?**
By the folder of the file. `site-packages` means library, Python's own folder means Python, anything else is yours.
Async recordings do not contain full paths, so this filter is hidden there.

**49. If you hide library code, is the result still correct?**
Yes. The hidden time is not deleted. It is given to your function that called the library, because that is the code
you can change.

**50. How is your project different from Datadog or Pyroscope?**
They are big paid or server-based systems for many machines. Mine is small and local, needs no code change, uses
Python 3.15's new built-in profiler, and has one special skill: it names the exact line that blocks an async event loop.

**51. Why does the app list not show the full command?**
A command can contain passwords or tokens. The page shows only the program name.

**52. Did you use a 3D library for the hologram effect?**
No. The browser can turn any element in 3D with CSS. The flamegraph is still d3-flame-graph, so clicks, search and text
keep working.

**53. Is the 3D only decoration?**
The shapes and sizes are real data. The turning itself is for exploring and for the look, so the graph starts almost
flat, and the same numbers are in a plain table.

**54. How do you know an app is frozen and not only slow?**
I set a limit. If its health page gives no answer within 2 seconds, I treat it as frozen. The user can change the limit.

**55. Why not use `sys.remote_exec` for the frozen app too?**
It asks the app's main thread to run code. A frozen main thread never does. So I read its memory from outside.

**56. What is `sys.monitoring`?**
A part of Python (PEP 669) that calls my function on events such as "function started". I can switch it off for functions I
do not care about, so it costs little.

**57. What is `sys.remote_exec`?**
A Python feature (PEP 768) that makes another running Python process run a script file. It needs the same Python version
and permission for that process.

**58. If exact is better, why is it not the default?**
It runs code inside the app. The sampling detector only looks from outside, so it is safer for a live app.

**59. What is a race condition? Did you have one?**
Two things happen at the same time and the result depends on the order. Two requests upgraded the database together and one
failed. A lock makes the second one wait.

**60. What is the difference between an image and a container?**
An image is the packed program. A container is that image while it is running.

**61. Why do both containers use the same image?**
Tachyon needs exactly the same Python version in the profiler and in the app.

**62. Why does the profiler need `SYS_PTRACE`?**
Linux does not let one program read another one's memory. This permission allows it, only for the profiler container.

**63. Why is the website plain HTML and not React?**
It only shows text and pictures. Plain HTML loads faster and needs no build step. React is for the dashboard, where the data
changes.

**64. What is GitHub Pages?**
A free GitHub service that shows files from a repository as a website.

**65. What is light mode?**
It takes 100 samples a second instead of 1000. It slows the app down less, but it can miss blocks shorter than 40 ms.

**66. Why do fewer samples cost less?**
The profiler uses the same processor as the app. If it wakes up less often, the app gets more time.

**67. Why did you write the pass rule before the test?**
So I could not choose a rule that fits the result. That keeps the test fair.

**68. Why are there two kinds of report?**
The PDF looks the same on every computer and on paper, so it is for printing and keeping. The HTML file opens in any browser and shows
the share of a function when you point at its bar.

**69. How do the page numbers get into the contents?**
The document is built twice. The first pass finds the page of each heading, and the second pass prints it.

**70. How does light mode work?**
Every colour is a CSS variable. A `data-theme` attribute on the page picks the light or the dark values.

**71. Why are there two graphs with the same data?**
People read graphs in different ways. The points show crowded moments well, and the bars show the length of each block well. The data
and the clicks are the same.

**72. How does the bar graph choose its scale?**
The function `scale` in `lib.js` picks a round step (1, 2, 5 or 10 times a power of ten), so there are at most six lines and the
highest bar always fits.

**73. Why does the report start with the result?**
A manager may read only one page. So the first page says how bad it is and what to do. The proof for developers comes after.

**74. Why is the report black and white?**
Offices rarely print in colour. If red means danger, that meaning is lost on paper. Boxes, stripes and words work on every printer.

**75. How do you make sure no colour comes back?**
A test builds a report with all three priorities, reads the drawing commands of every page and fails if one is not pure black or white.

**76. Why can an old PID not be recorded again?**
The system gives a program a new number each time it starts. When the program ends, its number is free and can go to another program.
That is why the list also compares the name before it says "running".

**77. How do you know that a slow result is not caused by the laptop?**
TachyonPulse measures the processor use of the whole computer while it records, with the psutil library. From 60% on it warns that the
times can be too long.

**78. Why 60%?**
I measured it. Below 45% the times changed little. At about 65% a calculation looked a third slower, and above 90% twice as slow.

**79. Why did the sleep not get slower on a busy laptop?**
`time.sleep(0.05)` only waits for the clock. It does not need the processor, so other programs do not disturb it.

**80. How does the full screen button work?**
It uses the Fullscreen API of the browser. `requestFullscreen()` makes one part of the page fill the screen and `exitFullscreen()` closes
it. The page is not loaded again, so nothing is lost.

**81. If TachyonPulse finds no blocks, is the app fast?**
Only for the code that ran in those seconds. If the app was hardly used, the result says so and asks for a new recording.

**82. How do you know that nobody used the app?**
Every sample shows where the event loop is. If it is in the waiting function (`select` or `_poll`) more than 99% of the time, the app had
almost nothing to do.

**83. How is the HTML report made safe?**
Names and code come from an unknown program, so every one goes through `html.escape()`. A name such as `<script>` is shown as text and
cannot run. A test checks this.

**84. Did you use AI in this project?**
Yes. Claude, an AI assistant, wrote much of the code and helped with the documents. The commits up to 29 Dec 2026 name it. I decided what to build, and I can explain how each
part works and why it was made that way.

**85. You found a setting that passed the 2% goal. Why did you not use it?**
Because it failed the second time. The first run said 0.9%, but the app was also slow without my tool that day. In a fairer run it was
2.1%. I had decided before that it must pass twice.

**86. Why is there no login?**
The tool can read another program's memory, so its page opens only on the same computer. To share it on a server, I would add login
and HTTPS first.

**87. Did you try the tool on a program you did not write?**
Yes, on two servers that come with Python: `http.server` and `pydoc`. That showed two mistakes, and I fixed both. They have no
event loop, but my tool said nothing blocked it. And a recording with very deep calls could not be opened.

**88. How does the tool know that an app has no event loop?**
Every running asyncio loop has the function `run_forever` in its stack. If no sample contains it, the app ran no asyncio loop.

**89. Why could a recording with deep calls not be opened?**
A flame graph is nested data: every call sits inside its caller. FastAPI's JSON writer stops when the nesting is too deep, at about 50
calls. Python's own `json` module goes much deeper, so I use that for flame graphs.

**90. Which software model did you use, and why?**
Incremental delivery with the V-model inside. I built one working piece after another, and every requirement has its own test. The
requirements were fixed from the start, so each one could be paired with a test.

**91. What are the four levels of testing in the V-model?**
Unit: one function. Integration: parts together, such as the API and the database. System: the finished program, used as a person does.
Acceptance: is every requirement met?

**92. What did the full test show?**
Every feature works. One goal is only partly met: the overhead is 0.5% on Windows but about 2.4% on Linux.

# Current status

| Part | Status |
|---|---|
| Week 1: attach command, target app | Done |
| Week 2: async view, flamegraph dashboard | Done |
| Blocker detector, SQLite storage, FastAPI server | Done |
| One-page website | Done, ready for GitHub Pages |
| Mid review check 1: find the hidden 50 ms sleep | Passed |
| Mid review check 2: overhead under 2% | Partly: met on Windows in light mode, 2.4% on Linux |
| Week 3: compare two profiles | Done |
| Week 3: live streaming | Done |
| Professional dashboard: app list, search, only my code, source lines | Done |
| Week 4: hung-app snapshots, HTML and PDF reports, sys.monitoring | Done |
| Docker Compose | Done, tested on Linux by GitHub |
| Final: report, slides, demo video | Done |
