"""REST API for the dashboard. Start it with `python -m tachyonpulse serve`."""

from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from tachyonpulse import folded, storage
from tachyonpulse.recorder import record
from tachyonpulse.sampler import SamplerError

app = FastAPI(title="TachyonPulse")
# The API can read other processes, so it only answers to this computer, not to a website that points here.
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])


class RecordRequest(BaseModel):
    pid: int = Field(gt=0)
    duration: int = Field(default=5, ge=1, le=60)
    mode: Literal["threads", "async"] = "threads"
    threshold_ms: float = Field(default=20, gt=0)


# Plain `def`, not `async def`: FastAPI runs these in worker threads, so a
# 5-second recording does not block our own event loop.
@app.post("/api/profiles", status_code=201)
def create_profile(request: RecordRequest):
    try:
        return {"id": record(**request.model_dump())}
    except SamplerError as error:
        raise HTTPException(422, str(error)) from error


@app.get("/api/profiles")
def list_profiles():
    return storage.list_profiles()


@app.get("/api/profiles/{profile_id}")
def get_profile(profile_id: int):
    profile = storage.get_profile(profile_id)
    if profile is None:
        raise HTTPException(404, "Profile not found")
    stacks = folded.parse(profile.pop("folded"))
    return {**profile, "top": folded.top_functions(stacks), "tree": folded.to_tree(stacks)}


@app.delete("/api/profiles/{profile_id}", status_code=204)
def delete_profile(profile_id: int):
    if not storage.delete_profile(profile_id):
        raise HTTPException(404, "Profile not found")


DASHBOARD = Path(__file__).resolve().parent.parent / "dashboard" / "dist"
if DASHBOARD.exists():  # created by `npm run build`
    app.mount("/", StaticFiles(directory=DASHBOARD, html=True))
