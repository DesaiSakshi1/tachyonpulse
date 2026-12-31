# Benchmarks

Machine: Intel Core i5-1135G7 (4 cores), Windows 11, Python 3.15.3. Date: 14 Dec 2026.

## 1. Detection of the hidden 50 ms block: passed

Goal (mid review): find a 50 ms `time.sleep()` inside an `async def` route without changing the target.

```
python -m target_app.app                # prints its PID
python -m tachyonpulse record <PID> -d 5   # while /blocking and /fast are being called
```

Result: 5 blocks found, **47.1 to 49.0 ms** each, all pointing to `target_app/app.py:62  time.sleep(0.05)`.
`/fast` was not reported. `target_app` contains no TachyonPulse code.
`tests/test_live_attach.py` repeats this check on a real process in every test run.

### Before and after the fix

`/blocking` and `/fast` were called 7 times each while recording for 5 seconds (`record <PID> -d 5`).
The second run used a temporary copy of `target_app` with only line 62 changed.

| Line 62 | Blocks over 20 ms | Length |
|---|---|---|
| `time.sleep(0.05)` | 4 | 48.6 to 49.5 ms |
| `await asyncio.sleep(0.05)` | 0 | none |

The recording is shorter than the 7 calls, so it caught 4 of them.

## 2. Overhead below 2%: met on Windows in light mode, not on Linux

**Method.** `python -m benchmarks.overhead` keeps the demo app fully busy: 32 connections call its cheapest page, `/health`.
This is the worst case, because the app has no free processor time. It compares requests per second with and without the
profiler, 5 seconds per round, in random order inside each block. "Control" is a second round with no profiler.

It ran on GitHub's machines on 26 Dec 2026 (`.github/workflows/benchmark.yml`): three Windows and three Linux machines,
20 blocks on each. The results of the three machines are averaged.

**Rule, fixed before this run:** a rate passes only if its mean drop plus two standard errors is below 2%.

| Round | Windows | Linux | Result |
|---|---|---|---|
| Control (no profiler) | -0.7% ± 0.8 | -0.7% ± 0.7 | Noise is about 1% |
| 50 samples/s | -0.1% ± 0.8 | +1.9% ± 0.7 | Windows passes, Linux not shown |
| **100 samples/s (light mode)** | +0.5% ± 0.7 | +2.4% ± 0.8 | **Windows passes, Linux misses** |
| 200 samples/s | +1.6% ± 0.7 | +4.5% ± 0.6 | Not shown on Windows, Linux misses |

The numbers are the mean drop in requests per second, ± one standard error.

An earlier run (one machine each, 30 blocks) measured the normal rate:

| Round | Windows | Linux |
|---|---|---|
| Control (no profiler) | -1.0% ± 1.6 | -0.4% ± 0.5 |
| 1000 samples/s (normal mode) | +9.0% ± 1.5 | +10.6% ± 0.8 |
| 200 samples/s | +3.0% ± 1.8 | +4.1% ± 0.6 |

**What this means**
- Normal mode does not meet the goal. It costs a fully busy app about 10%.
- Light mode (`--light`, 100 samples/s) meets it on Windows. On Linux it costs about 2.4%, a little too much.
- Three rates were tried, so the Windows pass is good evidence but not a final proof. It should be repeated.

**Two cheaper settings on Linux (27 Dec 2026).** Six Linux machines, 20 blocks on each, the same rule.
"Binary" is Tachyon's compact recording format.

| Round | Linux |
|---|---|
| Control (no profiler) | -0.1% ± 0.3 |
| 75 samples/s | +1.9% ± 0.3 |
| 75 samples/s, binary | +2.1% ± 0.3 |
| 100 samples/s (light mode) | +2.7% ± 0.3 |
| 100 samples/s, binary | +3.0% ± 0.3 |

None of them passes: 75 samples/s is the best, but 1.9 plus two standard errors is 2.5. The binary format did not help.
So light mode stays at 100 samples/s, and the 2% goal is still open on Linux.

**Only the main thread (29 Dec 2026).** The event loop normally runs in the main thread, so reading only that thread is less work.
Ten Linux machines, 20 blocks on each. Before the run I decided: take the highest rate that passes, then measure it again.

| Round | Linux | Hidden 50 ms sleep found (laptop) |
|---|---|---|
| Control (no profiler) | -1.2% ± 0.4 | |
| 100 samples/s, all threads (light mode) | +1.4% ± 0.4 | 20 of 20 |
| 100 samples/s, main thread | +0.9% ± 0.4 | 20 of 20 |
| 75 samples/s, main thread | +0.5% ± 0.5 | 20 of 20 |
| 50 samples/s, main thread | +0.8% ± 0.4 | 14 of 20 |

By the rule, 100 samples/s of the main thread passes. I do not count it yet: the control should be near zero, but it is -1.2%, so the
baseline rounds were slow by chance and every number looks too good. Against the average of both rounds without a profiler, the main thread
costs about 1.5%, too close to 2% to be sure. A second run with this fairer comparison decides.

**The second run (30 Dec 2026).** Ten Linux machines, 30 blocks on each, compared with the average of both rounds without a profiler:

| Round | Linux | Plus two standard errors |
|---|---|---|
| Control (no profiler) | -0.3% ± 0.2 | |
| 100 samples/s, all threads (light mode) | +2.5% ± 0.3 | 3.1% |
| 100 samples/s, main thread | +2.1% ± 0.25 | 2.6% |

It does not pass. The control is close to zero this time, so these numbers are the more reliable ones, and the first pass was luck.
Light mode stays as it is: reading only the main thread saves about 0.3% but would miss an event loop in another thread.
The 2% goal is met on Windows and still open on Linux, where light mode costs about 2.4%.

**What light mode still finds.** On the demo app, 20 calls to the hidden 50 ms sleep were recorded at each rate:

| Samples/s | Found | Measured length |
|---|---|---|
| 1000 | 20 of 20 | 47.5 to 49.7 ms |
| 200 | 20 of 20 | 44.5 to 50.0 ms |
| 100 (light mode) | 20 of 20 | 39.6 to 40.2 ms |
| 50 | 17 of 20 | 20.1 to 40.4 ms |

Light mode reads one block about 10 ms short, and it can miss blocks shorter than 40 ms.

### The first run, on my laptop (14 Dec): not clear

Method: `python -m benchmarks.overhead`. 12 blocks, 5 seconds per round, 32 connections calling `/health`,
rounds in random order inside each block. "Control" is a second round with **no profiler**, so it shows pure noise.

| Round | Mean drop against baseline | Standard error | Median drop |
|---|---|---|---|
| Control (no profiler) | +3.42% | 1.33 | +4.17% |
| Profiler, 1000 samples/s | +3.05% | 1.55 | +3.73% |
| Profiler, 200 samples/s | +2.90% | 1.50 | +2.49% |

Load generator CPU: 30% of one core, so the load generator was not the limit.

**What this means:** two rounds with no profiler differ by as much as a round with it. The profiler's effect is
hidden inside the noise, so this run neither proves nor disproves the 2% goal. An earlier, simpler run without
a control gave a mean drop of 3.41% (standard error 1.63).

The laptop was on battery (27%), in Balanced mode, with about 20% of the CPU used by other programs.

## 3. A busy computer makes good code look slow

**Question.** Do other programs change the block times that TachyonPulse shows?

**Method.** `python -m benchmarks.busy_computer PID` records the demo app for 3 seconds while 0, 2, 4, 6 or 8 other programs
keep the processor busy. The laptop has 4 cores and 8 threads. Two rounds, 27 Dec 2026. The code of the app never changed.
Each cell is the median block of round 1 / round 2, in ms.

| Other programs | Computer busy | `cpu()`, calculation | `json_heavy()`, JSON | `blocking()`, sleep |
|---|---|---|---|---|
| 0 | 23% / 40% | 26.7 / 28.8 | 31.4 / 36.9 | 49.0 / 49.0 |
| 2 | 45% / 67% | 28.0 / 40.7 | 31.6 / 38.2 | 49.2 / 49.0 |
| 4 | 65% / 79% | 35.2 / 51.8 | 37.1 / 46.5 | 48.4 / 49.0 |
| 6 | 91% / 96% | 54.3 / 60.3 | 47.1 / 52.5 | 48.9 / 49.3 |
| 8 | 100% / 100% | 52.0 / 54.9 | 37.6 / 46.0 | 38.4 / 33.4 |

**Result.** Up to 45% busy, the calculation changed little. At 65% and 67% it looked 32% and 41% slower, and above 90% about twice as
slow. The sleep needs no processor, so it stayed the same. At 100% it even looked shorter, probably because the profiler itself had to wait
and missed samples. So the warning starts at 60%.

**Limits.** One laptop, two rounds, short recordings. The load is an average, so a short peak can be missed. It counts all programs
together, including the app that is recorded.
