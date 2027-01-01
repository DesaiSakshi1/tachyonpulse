"""REST and WebSocket API for the dashboard. Start it with `python -m tachyonpulse serve`."""

import asyncio
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Query, Response, WebSocket, WebSocketDisconnect, status
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from tachyonpulse import blocker, diff, folded, hung, live, processes, recorder, report, report_html, sources, storage
from tachyonpulse.sampler import SamplerError

app = FastAPI(title="TachyonPulse")
# The API can read other processes, so it only answers to this computer, not to a website that points here.
LOCAL_HOSTS = ["127.0.0.1", "localhost"]
app.add_middleware(TrustedHostMiddleware, allowed_hosts=LOCAL_HOSTS)


class RecordRequest(BaseModel):
    pid: int = Field(gt=0)
    duration: int = Field(default=5, ge=1, le=60)
    mode: Literal["threads", "light", "exact", "async"] = "threads"
    threshold_ms: float = Field(default=blocker.DEFAULT_THRESHOLD_MS, gt=0)


@app.get("/api/processes")
def list_processes() -> list[dict]:
    """The Python apps running on this computer, for the process picker."""
    return processes.list_python()


# Plain `def`, not `async def`: FastAPI runs these in worker threads, so a
# 5-second recording does not block our own event loop.
@app.post("/api/profiles", status_code=201)
def create_profile(request: RecordRequest) -> dict:
    try:
        return {"id": recorder.record(**request.model_dump())}
    except SamplerError as error:
        raise HTTPException(422, str(error)) from error


@app.get("/api/profiles")
def list_profiles() -> list[dict]:
    return storage.list_profiles()


@app.get("/api/profiles/{profile_id}")
def get_profile(profile_id: int) -> JSONResponse:
    profile = storage.get_profile(profile_id)
    if profile is None:
        raise HTTPException(404, "Profile not found")
    stacks = folded.parse(profile.pop("folded"))
    source = {f"{b['file']}:{b['line']}": sources.around(b) for b in profile["blockers"]}
    warning = recorder.busy_warning(profile)
    # JSONResponse, because FastAPI's own JSON writer fails on trees more than about 40 calls deep
    return JSONResponse(
        {
            **profile,
            "warning": warning,
            "idle": folded.is_idle(stacks),
            "source": source,
            "top": folded.top_functions(stacks),
            "tree": folded.to_tree(stacks),
        }
    )


@app.get("/api/profiles/{profile_id}/report")
def download_report(profile_id: int, form: Literal["pdf", "html"] = "pdf") -> Response:
    """The recording as one file for someone who does not have TachyonPulse: a PDF to print, or a page to click."""
    profile = storage.get_profile(profile_id)
    if profile is None:
        raise HTTPException(404, "Profile not found")
    name = f"tachyonpulse-report-{profile_id}.{form}"
    headers = {"Content-Disposition": f'attachment; filename="{name}"'}
    if form == "html":
        return HTMLResponse(report_html.build(profile), headers=headers)
    return Response(report.build(profile), media_type="application/pdf", headers=headers)


@app.delete("/api/profiles/{profile_id}", status_code=204)
def delete_profile(profile_id: int) -> None:
    if not storage.delete_profile(profile_id):
        raise HTTPException(404, "Profile not found")


def _summary(profile: dict) -> dict:
    shown = {key: profile[key] for key in ("id", "pid", "name", "created_at", "duration", "mode")}
    return shown | {"warning": recorder.busy_warning(profile)}


@app.get("/api/diff")
def compare_profiles(before: int, after: int) -> JSONResponse:
    """Compare two saved recordings: which functions take a bigger share of the time in `after`."""
    profiles = [storage.get_profile(profile_id) for profile_id in (before, after)]
    if None in profiles:
        raise HTTPException(404, "Profile not found")
    old, new = profiles
    if old["mode"] != new["mode"]:
        raise HTTPException(422, "Both recordings must use the same mode (Threads or Async)")
    old_stacks, new_stacks = folded.parse(old.pop("folded")), folded.parse(new.pop("folded"))
    return JSONResponse(
        {
            "before": _summary(old),
            "after": _summary(new),
            "functions": diff.compare_functions(old_stacks, new_stacks),
            "kinds": old["kinds"] | new["kinds"],
            "tree": diff.compare_tree(old_stacks, new_stacks),
        }
    )


def _from_this_computer(socket: WebSocket) -> bool:
    """Browsers send an Origin header but do not apply CORS to WebSockets, so a page from another site could
    otherwise open a stream. Tools without a browser send no Origin and are allowed."""
    origin = socket.headers.get("origin")
    return origin is None or urlsplit(origin).hostname in LOCAL_HOSTS


@app.websocket("/api/live")
async def live_stream(socket: WebSocket, pid: int, mode: str = "threads") -> None:
    """Send the newest window of samples every WINDOW_SECONDS until the browser leaves or the target stops."""
    if not _from_this_computer(socket) or pid <= 0 or mode not in ("threads", "light", "async"):
        await socket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    await socket.accept()
    number = total = 0
    try:
        while True:
            # Tachyon runs in a worker thread, so the server keeps answering other requests meanwhile.
            window = await asyncio.to_thread(recorder.capture, pid, live.WINDOW_SECONDS, mode)
            message = live.snapshot(window, number + 1, total)
            number, total = message["window"], message["total_samples"]
            await socket.send_json(message)
    except SamplerError as error:
        await socket.send_json({"error": str(error)})
        await socket.close()
    except WebSocketDisconnect:
        pass  # the browser closed the live view


class SnapshotRequest(BaseModel):
    pid: int = Field(gt=0)


@app.post("/api/snapshots", status_code=201)
def create_snapshot(request: SnapshotRequest) -> dict:
    """Save what every thread and task of a process is doing right now."""
    try:
        return {"id": hung.take(request.pid, "Taken by hand")}
    except SamplerError as error:
        raise HTTPException(422, str(error)) from error


@app.get("/api/snapshots")
def list_snapshots() -> list[dict]:
    return storage.list_snapshots()


@app.get("/api/snapshots/{snapshot_id}")
def get_snapshot(snapshot_id: int) -> dict:
    snapshot = storage.get_snapshot(snapshot_id)
    if snapshot is None:
        raise HTTPException(404, "Snapshot not found")
    return hung.describe(snapshot)


@app.delete("/api/snapshots/{snapshot_id}", status_code=204)
def delete_snapshot(snapshot_id: int) -> None:
    if not storage.delete_snapshot(snapshot_id):
        raise HTTPException(404, "Snapshot not found")


@app.websocket("/api/watch")
async def watch_health(
    socket: WebSocket,
    pid: int,
    url: str,
    timeout: Annotated[float, Query(ge=0.5, le=30)] = hung.DEFAULT_TIMEOUT_SECONDS,
) -> None:
    """Send every health check. When the app hangs, the message also holds the snapshot taken at that moment."""
    if not _from_this_computer(socket) or pid <= 0:
        await socket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    await socket.accept()
    try:
        watch = hung.Watch(pid, url, timeout)
        while True:
            check = await asyncio.to_thread(watch.step)
            if check["snapshot"]:
                check["snapshot"] = hung.describe(storage.get_snapshot(check["snapshot"]))
            await socket.send_json(check)
            await asyncio.sleep(hung.CHECK_EVERY_SECONDS)
    except (ValueError, SamplerError) as error:
        await socket.send_json({"error": str(error)})
        await socket.close()
    except WebSocketDisconnect:
        pass  # the browser closed the page


DASHBOARD = Path(__file__).resolve().parent.parent / "dashboard" / "dist"
if DASHBOARD.exists():  # created by `npm run build`
    app.mount("/", StaticFiles(directory=DASHBOARD, html=True))
