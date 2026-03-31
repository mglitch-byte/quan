from __future__ import annotations

from fastapi import APIRouter, Request


router = APIRouter(prefix="/api/health", tags=["health"])


@router.get("/live")
async def live() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
async def ready(request: Request) -> dict[str, str]:
    container = request.app.state.container
    snapshot = await container.state_store.snapshot()
    return {"status": snapshot.status}

