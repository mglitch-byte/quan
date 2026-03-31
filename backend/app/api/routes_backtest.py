from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.auth.deps import require_admin
from app.schemas.backtest import BacktestRequest


router = APIRouter(prefix="/api/backtest", tags=["backtest"], dependencies=[Depends(require_admin)])


@router.post("/run")
async def run_backtest(request: Request, payload: BacktestRequest):
    container = request.app.state.container
    return await container.backtester.run(payload)
