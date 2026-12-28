# Review demo: 5 minutes, screen shared

Before the call (5 minutes early):
1. Terminal 1: `python -m target_app.app`. Note the PID it prints.
2. Terminal 2: `python -m tachyonpulse serve`, then open http://localhost:8000.
3. Terminal 3, ready to paste (it calls the slow routes while recording):
   `1..40 | ForEach-Object { foreach ($r in 'blocking','cpu','json-heavy','fast') { Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8001/$r | Out-Null } }`
4. Close every other window and notification.

| Time | Show | Say |
|---|---|---|
| 0:00 | The start page | "TachyonPulse finds the line of code that freezes a running Python async app. It attaches by PID, so the app needs no changes and no restart." |
| 0:40 | Start terminal 3, press Record next to target_app.app | "It uses Python 3.15's new built-in sampling profiler. It reads the app's stack about 1000 times a second from outside." |
| 1:30 | The sentence on top and the timeline | "The answer comes first. Every point is a moment the event loop was blocked. Red is over 100 ms. The Bar graph button shows the same data as bars." |
| 2:20 | Blocking lines: click `time.sleep(0.05)` | "The same line is grouped, and I see the source code. The planted `time.sleep(0.05)` is found at line 64, about 50 ms each time." |
| 3:00 | The flamegraph, click a red bar, then untick Only my code | "Wider means more time. Red bars blocked the event loop. Framework code is hidden until I ask for it." |
| 3:30 | Compare with an older recording | "Here I compare two recordings, for example before and after a code change. Shares, not seconds, so different lengths compare fairly." |
| 4:10 | Terminal: `python -m pytest -q` | "134 tests, some of them on real processes." |
| 4:40 | README status table | "All planned features are done. In light mode the app loses 0.5% on Windows, which meets the 2% goal. On Linux it is 2.4%, so I still have work there." |

Extra, if there is time: press Health next to the app, Start watching, then open http://127.0.0.1:8001/hang. The page shows the exact
line the app is stuck on.

If something fails during the call: say what happened, then show the saved recording from the list instead.
