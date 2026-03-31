from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.auth.deps import require_admin


router = APIRouter(prefix="/api/control", tags=["control"], dependencies=[Depends(require_admin)])


@router.post("/start")
async def start_runtime(request: Request):
    container = request.app.state.container
    await container.runtime.start()
    return await container.state_store.snapshot()


@router.post("/stop")
async def stop_runtime(request: Request):
    container = request.app.state.container
    await container.runtime.stop()
    return await container.state_store.snapshot()


@router.post("/kill-switch")
async def kill_switch(request: Request):
    container = request.app.state.container
    container.runtime.engage_kill_switch("Manual kill switch engaged from dashboard")
    return await container.state_store.snapshot()


@router.post("/reset-kill-switch")
async def reset_kill_switch(request: Request):
    container = request.app.state.container
    container.runtime.reset_kill_switch()
    return await container.state_store.snapshot()
