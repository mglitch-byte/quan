from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.auth.deps import require_admin
from app.schemas.backtest import OptimizationRequest


router = APIRouter(prefix="/api/optimize", tags=["optimization"], dependencies=[Depends(require_admin)])


@router.post("/run")
async def run_optimization(request: Request, payload: OptimizationRequest):
    container = request.app.state.container
    return await container.optimizer.run(payload)
