"""Runs INSIDE the profiled app for a few seconds, then removes itself. exact.py puts it there with sys.remote_exec.

It asks Python itself (sys.monitoring) to report each time one of the app's own coroutines starts, pauses, goes on
or ends. The time in between is how long that coroutine held the event loop: exact, not estimated from samples.
Everything lives inside one function, so no name is left behind in the app.
"""


def start(seconds: float, threshold_ms: float, output: str, deadline: float) -> None:
    import inspect
    import json
    import os
    import sys
    import threading
    import time

    if time.time() > deadline:
        return  # the app was too busy to run this in time, and nobody is waiting for the answer any more

    monitoring, events = sys.monitoring, sys.monitoring.events
    clock = time.perf_counter
    python_folder = os.path.dirname(os.__file__) + os.sep
    max_lines = 10_000  # per step: a long loop inside a coroutine must not be slowed down line by line
    watched = set()  # the code of the app's own coroutines
    blocks = []
    local = threading.local()  # each thread has its own stack of running coroutines
    began = clock()

    def write(result):
        with open(output + ".part", "w", encoding="utf-8") as file:
            json.dump(result, file)
        os.replace(output + ".part", output)  # the reader never sees a half-written file

    tool = next((n for n in (monitoring.PROFILER_ID, 3, 4) if monitoring.get_tool(n) is None), None)
    if tool is None:
        write({"error": "other tools already use every free sys.monitoring slot of this app"})
        return
    monitoring.use_tool_id(tool, "tachyonpulse")

    class Step:
        """One coroutine from the moment it gets the event loop until it gives it back."""

        def __init__(self, code, line):
            self.code, self.line = code, line
            self.start = self.line_start = clock()
            self.blamed = 0.0  # seconds already reported for a coroutine this one awaits
            self.worst, self.worst_line, self.lines = 0.0, line, 0

        def next_line(self, line, now):
            if now - self.line_start > self.worst:
                self.worst, self.worst_line = now - self.line_start, self.line
            self.line, self.line_start = line, now

    def is_own_coroutine(code):
        file = code.co_filename
        return (
            code.co_flags & (inspect.CO_COROUTINE | inspect.CO_ASYNC_GENERATOR)
            and not file.startswith(("<", python_folder))
            and "site-packages" not in file
            and "dist-packages" not in file
        )

    def enter(code, _offset, *_):
        if code not in watched:
            if not is_own_coroutine(code):
                return monitoring.DISABLE  # never ask again for this function: this keeps the cost near zero
            watched.add(code)
            monitoring.set_local_events(tool, code, events.LINE)
        if not hasattr(local, "steps"):
            local.steps = []
        local.steps.append(Step(code, sys._getframe(1).f_lineno))

    def line(code, number):
        steps = getattr(local, "steps", None)
        if steps and steps[-1].code is code:
            step = steps[-1]
            step.next_line(number, clock())
            step.lines += 1
            if step.lines > max_lines:
                monitoring.set_local_events(tool, code, events.NO_EVENTS)

    def leave(code, _offset, _value):
        if code not in watched:
            # None for a coroutine that was already running: its next step must still be seen.
            return None if is_own_coroutine(code) else monitoring.DISABLE
        steps = getattr(local, "steps", None)
        if not steps or steps[-1].code is not code:
            return None  # it was already running when the probe started
        now = clock()
        step = steps.pop()
        step.next_line(0, now)
        duration = now - step.start - step.blamed
        if 1000 * duration > threshold_ms:
            step.blamed += duration
            blocks.append(
                {
                    "coroutine": code.co_qualname,
                    "function": code.co_qualname,
                    "file": os.path.abspath(code.co_filename),
                    "line": step.worst_line,
                    "start_ms": round(1000 * (step.start - began), 1),
                    "duration_ms": round(1000 * duration, 1),
                }
            )
        if steps:  # the coroutine that awaits this one is not to blame for the same time again
            steps[-1].blamed += step.blamed
            steps[-1].line_start += step.blamed
        return None

    # Python does not let a callback switch these two off for one function, so they must not return DISABLE.
    def throw(code, offset, error):
        if code in watched or is_own_coroutine(code):
            enter(code, offset, error)

    def unwind(code, offset, error):
        if code in watched:
            leave(code, offset, error)

    def stop():
        monitoring.free_tool_id(tool)  # also removes every event and callback
        write({"blocks": blocks})

    callbacks = {
        events.PY_START: enter,
        events.PY_RESUME: enter,
        events.PY_THROW: throw,
        events.LINE: line,
        events.PY_YIELD: leave,
        events.PY_RETURN: leave,
        events.PY_UNWIND: unwind,
    }
    for event, callback in callbacks.items():
        monitoring.register_callback(tool, event, callback)
    monitoring.set_events(tool, sum(event for event in callbacks if event != events.LINE))
    timer = threading.Timer(seconds, stop)
    timer.daemon = True  # never keeps the app alive when it wants to exit
    timer.start()
