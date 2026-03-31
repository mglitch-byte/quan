from __future__ import annotations

import asyncio

from app.core.config import Settings
from app.schemas.market import OrderBookDigest, OrderBookLevel, OrderFlowFeatures
from app.schemas.trading import DashboardSnapshot, EquityPoint, PortfolioSnapshot, PositionState, RiskSnapshot, SignalDecision


def build_initial_snapshot(settings: Settings) -> DashboardSnapshot:
    portfolio = PortfolioSnapshot(
        starting_balance=settings.starting_balance,
        equity=settings.starting_balance,
        realized_pnl=0.0,
        unrealized_pnl=0.0,
        fees_paid=0.0,
        daily_pnl=0.0,
        position=PositionState(),
    )
    risk = RiskSnapshot(
        daily_loss_limit=settings.daily_loss_limit,
        max_drawdown=settings.max_drawdown,
        current_daily_loss=0.0,
        current_drawdown=0.0,
        risk_on=True,
        kill_switch=False,
    )
    signal = SignalDecision(
        signal="hold",
        confidence=0.0,
        model_score=0.0,
        heuristic_score=0.0,
        combined_score=0.0,
        rl_action="hold",
        expected_edge_bps=0.0,
        rationale=["Runtime warming up"],
    )
    orderflow = OrderFlowFeatures(
        obi=0.0,
        spread_bps=0.0,
        mean_flow=0.0,
        trend_flow=0.0,
        volatility=0.0,
        momentum=0.0,
        bid_wall_ratio=0.0,
        ask_wall_ratio=0.0,
        depth_pressure=0.0,
        spoofing_score=0.0,
    )
    orderbook = OrderBookDigest(
        exchange="binance",
        symbol=settings.symbol,
        best_bid=0.0,
        best_ask=0.0,
        mid_price=0.0,
        spread_bps=0.0,
        bids=[OrderBookLevel(price=0.0, quantity=0.0)],
        asks=[OrderBookLevel(price=0.0, quantity=0.0)],
    )
    return DashboardSnapshot(
        status="starting",
        environment=settings.app_env,
        symbol=settings.symbol,
        portfolio=portfolio,
        risk=risk,
        current_signal=signal,
        orderflow=orderflow,
        orderbook=orderbook,
        equity_curve=[EquityPoint(equity=settings.starting_balance, pnl=0.0)],
    )


class MarketStateStore:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._lock = asyncio.Lock()
        self._snapshot = build_initial_snapshot(settings)

    async def snapshot(self) -> DashboardSnapshot:
        async with self._lock:
            return self._snapshot.model_copy(deep=True)

    async def set_status(self, status: str) -> DashboardSnapshot:
        async with self._lock:
            self._snapshot.status = status  # type: ignore[assignment]
            return self._snapshot.model_copy(deep=True)

    async def update_runtime(
        self,
        portfolio: PortfolioSnapshot,
        risk: RiskSnapshot,
        signal: SignalDecision,
        orderflow: OrderFlowFeatures,
        orderbook: OrderBookDigest,
        feature_importance: dict[str, float],
        arbitrage: list,
        spoofing_events: list,
        trade=None,
    ) -> DashboardSnapshot:
        async with self._lock:
            self._snapshot.last_update = portfolio.timestamp
            self._snapshot.portfolio = portfolio
            self._snapshot.risk = risk
            self._snapshot.current_signal = signal
            self._snapshot.orderflow = orderflow
            self._snapshot.orderbook = orderbook
            self._snapshot.feature_importance = feature_importance
            self._snapshot.arbitrage = arbitrage
            self._snapshot.spoofing_events = spoofing_events[:8]

            if trade is not None:
                self._snapshot.trades.insert(0, trade)
                self._snapshot.trades = self._snapshot.trades[:40]

            self._snapshot.equity_curve.append(
                EquityPoint(timestamp=portfolio.timestamp, equity=portfolio.equity, pnl=portfolio.daily_pnl)
            )
            self._snapshot.equity_curve = self._snapshot.equity_curve[-self.settings.dashboard_history :]
            return self._snapshot.model_copy(deep=True)

