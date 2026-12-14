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

## 2. Overhead below 2%: not proven yet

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

**Next:** repeat plugged in, with Teams, OneDrive and the browser closed. The control must be close to 0% before
the profiler numbers can be trusted.
