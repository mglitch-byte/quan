from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.market import ArbitrageOpportunity, OrderBookDigest, OrderFlowFeatures, SpoofingEvent, utc_now


class SignalDecision(BaseModel):
    timestamp: datetime = Field(default_factory=utc_now)
    signal: Literal["buy", "sell", "hold"]
    confidence: float
    model_score: float
    heuristic_score: float
    combined_score: float
    rl_action: Literal["buy", "sell", "hold"]
    expected_edge_bps: float
    execution_allowed: bool = True
    execution_trust: float = 1.0
    blocked_reason: str | None = None
    rationale: list[str] = Field(default_factory=list)


class PositionState(BaseModel):
    side: Literal["long", "short", "flat"] = "flat"
    quantity: float = 0.0
    avg_entry_price: float = 0.0
    mark_price: float = 0.0
    unrealized_pnl: float = 0.0


class TradeRecord(BaseModel):
    trade_id: str
    timestamp: datetime = Field(default_factory=utc_now)
    venue: str
    symbol: str
    side: Literal["buy", "sell"]
    quantity: float
    fill_price: float
    notional: float
    fees: float
    slippage_bps: float
    signal: Literal["buy", "sell", "hold"]
    confidence: float
    realized_pnl: float
    reason: str


class PortfolioSnapshot(BaseModel):
    timestamp: datetime = Field(default_factory=utc_now)
    starting_balance: float
    equity: float
    realized_pnl: float
    unrealized_pnl: float
    fees_paid: float
    daily_pnl: float
    position: PositionState


class RiskSnapshot(BaseModel):
    timestamp: datetime = Field(default_factory=utc_now)
    daily_loss_limit: float
    max_drawdown: float
    current_daily_loss: float
    current_drawdown: float
    risk_on: bool
    kill_switch: bool
    rejection_reason: str | None = None


class EquityPoint(BaseModel):
    timestamp: datetime = Field(default_factory=utc_now)
    equity: float
    pnl: float


class DashboardSnapshot(BaseModel):
    status: Literal["starting", "running", "stopped", "degraded"]
    environment: str
    symbol: str
    last_update: datetime = Field(default_factory=utc_now)
    portfolio: PortfolioSnapshot
    risk: RiskSnapshot
    current_signal: SignalDecision
    orderflow: OrderFlowFeatures
    orderbook: OrderBookDigest
    trades: list[TradeRecord] = Field(default_factory=list)
    equity_curve: list[EquityPoint] = Field(default_factory=list)
    arbitrage: list[ArbitrageOpportunity] = Field(default_factory=list)
    spoofing_events: list[SpoofingEvent] = Field(default_factory=list)
    feature_importance: dict[str, float] = Field(default_factory=dict)

