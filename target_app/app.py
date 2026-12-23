"""Chaotic demo service: a FastAPI app with deliberate performance bugs.

Run:  python -m target_app.app       (prints the PID to give to TachyonPulse)
It knows nothing about TachyonPulse: no imports, no hooks.
"""

import asyncio
import json
import os
import threading
import time
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

BIG_JSON = json.dumps([{"id": i, "name": f"user-{i}", "tags": ["a", "b", "c"]} for i in range(40_000)])
leaked = []
stock_lock = threading.Lock()
stock_lock.acquire()  # as if a job took it and crashed before giving it back


def background_worker():
    """A normal thread that wakes up and does a little work, like a queue consumer."""
    while True:
        sum(i * i for i in range(5_000))
        time.sleep(0.1)


@asynccontextmanager
async def lifespan(_app):
    threading.Thread(target=background_worker, name="worker", daemon=True).start()
    yield


app = FastAPI(title="Chaotic target app", lifespan=lifespan)


@app.get("/health")
async def health():
    return {"status": "ok", "pid": os.getpid()}


@app.get("/fast")
async def fast():
    """Healthy endpoint: waits without blocking anyone."""
    await asyncio.sleep(0.001)
    return {"ok": True}


def burn_cpu(n):
    return sum(i * i for i in range(n))


@app.get("/cpu")
async def cpu():
    """Bug: heavy calculation directly on the event loop."""
    return {"result": burn_cpu(400_000)}


@app.get("/blocking")
async def blocking():
    """Bug: time.sleep() freezes the whole event loop for 50 ms."""
    time.sleep(0.05)
    return {"ok": True}


async def load_users():
    return json.loads(BIG_JSON)


async def user_service():
    return await load_users()


@app.get("/json-heavy")
async def json_heavy():
    """Bug: a big synchronous json.loads() hidden inside nested coroutines."""
    return {"users": len(await user_service())}


@app.get("/leak")
async def leak():
    """Bug: every call keeps 1 MB forever."""
    leaked.append(bytearray(1_000_000))
    return {"leaked_mb": len(leaked)}


@app.get("/hang")
async def hang():
    """Bug: waits for a lock that nobody gives back, so the whole app stops answering for 15 seconds."""
    return {"got_lock": stock_lock.acquire(timeout=15)}


if __name__ == "__main__":
    print(f"Target app PID: {os.getpid()}", flush=True)
    uvicorn.run(app, host="127.0.0.1", port=8001, log_level="warning")
