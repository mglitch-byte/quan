from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from app.schemas.trading import EquityPoint, TradeRecord


class BacktestRequest(BaseModel):
    symbol: str = "BTCUSDT"
    steps: int = Field(default=360, ge=50, le=5000)
    initial_balance: float = 100000.0
    start_price: float = 67000.0
    signal_threshold: float = 0.18
    min_confidence: float = 0.15
    risk_per_trade: float = 0.005
    fee_bps: float = 4.0
    slippage_bps: float = 1.5
    sequence_window: int = 32


class BacktestMetrics(BaseModel):
    net_pnl: float
    sharpe_ratio: float
    max_drawdown: float
    win_rate: float
    trades: int
    average_trade_pnl: float


class BacktestResponse(BaseModel):
    metrics: BacktestMetrics
    equity_curve: list[EquityPoint]
    trades: list[TradeRecord]
    parameters: dict[str, Any]


class OptimizationRequest(BaseModel):
    base_request: BacktestRequest = Field(default_factory=BacktestRequest)
    parameter_grid: dict[str, list[float]] = Field(
        default_factory=lambda: {
            "signal_threshold": [0.12, 0.16, 0.2, 0.24],
            "min_confidence": [0.1, 0.15, 0.2],
            "risk_per_trade": [0.0025, 0.005, 0.0075],
        }
    )
    max_trials: int = Field(default=18, ge=1, le=64)


class OptimizationTrial(BaseModel):
    parameters: dict[str, float]
    sharpe_ratio: float
    net_pnl: float
    max_drawdown: float


class OptimizationResponse(BaseModel):
    best_parameters: dict[str, float]
    best_backtest: BacktestResponse
    leaderboard: list[OptimizationTrial]
