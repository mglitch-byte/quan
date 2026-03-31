from __future__ import annotations

import math

import numpy as np

from app.core.config import Settings
from app.data.feature_engineering import OrderFlowFeatureEngine
from app.data.synthetic import SyntheticMarketGenerator
from app.execution.costs import ExecutionCostModel
from app.execution.engine import ExecutionEngine
from app.execution.manipulation import ExecutionIntelligenceFilter, SpoofingDetector
from app.risk.manager import RiskManager
from app.schemas.backtest import BacktestMetrics, BacktestRequest, BacktestResponse
from app.schemas.trading import EquityPoint
from app.services.arbitrage import ArbitrageEngine
from app.services.signals import SignalEngine


class OrderBookBacktester:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def run(self, request: BacktestRequest) -> BacktestResponse:
        tuned_settings = self.settings.model_copy(
            update={
                "symbol": request.symbol,
                "start_price": request.start_price,
                "starting_balance": request.initial_balance,
                "signal_threshold": request.signal_threshold,
                "min_signal_confidence": request.min_confidence,
                "risk_per_trade": request.risk_per_trade,
                "taker_fee_bps": request.fee_bps,
                "slippage_bps": request.slippage_bps,
                "sequence_window": request.sequence_window,
                "demo_mode": True,
                "paper_trading": True,
            }
        )

        generator = SyntheticMarketGenerator(request.symbol, request.start_price, tuned_settings.binance_depth_levels)
        feature_engine = OrderFlowFeatureEngine(request.sequence_window)
        spoofing_detector = SpoofingDetector(tuned_settings)
        cost_model = ExecutionCostModel(tuned_settings)
        risk_manager = RiskManager(tuned_settings)
        execution_engine = ExecutionEngine(tuned_settings, cost_model, risk_manager)
        execution_filter = ExecutionIntelligenceFilter(tuned_settings)
        arbitrage_engine = ArbitrageEngine(tuned_settings, cost_model)
        signal_engine = SignalEngine(tuned_settings)

        equity_curve: list[EquityPoint] = []
        trades = []
        last_equity = tuned_settings.starting_balance

        for _ in range(request.steps):
            snapshot = await generator.next_binance_snapshot()
            kraken_quote = await generator.next_kraken_quote()

            spoofing_score, _events = spoofing_detector.evaluate(snapshot)
            features = feature_engine.update(snapshot, spoofing_score)
            arbitrage = arbitrage_engine.detect(snapshot, kraken_quote)
            decision, _importance = signal_engine.generate_decision(features, arbitrage)
            allowed, blocked_reason, trust = execution_filter.assess(features, decision, arbitrage)
            decision.execution_allowed = allowed
            decision.blocked_reason = blocked_reason
            decision.execution_trust = trust

            trade = await execution_engine.execute_signal(decision, snapshot, features)
            portfolio = execution_engine.mark_to_market(snapshot.mid_price)
            signal_engine.observe_reward(portfolio.equity - last_equity, features)
            last_equity = portfolio.equity

            if trade is not None:
                trades.append(trade)
            equity_curve.append(EquityPoint(timestamp=portfolio.timestamp, equity=portfolio.equity, pnl=portfolio.daily_pnl))

        metrics = self._metrics(equity_curve, trades)
        return BacktestResponse(
            metrics=metrics,
            equity_curve=equity_curve,
            trades=trades,
            parameters=request.model_dump(),
        )

    def _metrics(self, equity_curve: list[EquityPoint], trades: list) -> BacktestMetrics:
        equities = np.array([point.equity for point in equity_curve], dtype=np.float64)
        returns = np.diff(equities) / np.maximum(equities[:-1], 1e-9)
        sharpe = 0.0
        if len(returns) > 1 and np.std(returns) > 0:
            sharpe = float(np.sqrt(252.0) * np.mean(returns) / np.std(returns))

        running_max = np.maximum.accumulate(equities)
        drawdowns = running_max - equities
        max_drawdown = float(drawdowns.max()) if len(drawdowns) else 0.0

        wins = [trade.realized_pnl for trade in trades if trade.realized_pnl > 0]
        average_trade = float(np.mean([trade.realized_pnl for trade in trades])) if trades else 0.0

        return BacktestMetrics(
            net_pnl=float(equities[-1] - equities[0]) if len(equities) else 0.0,
            sharpe_ratio=0.0 if math.isnan(sharpe) else sharpe,
            max_drawdown=max_drawdown,
            win_rate=float(len(wins) / len(trades)) if trades else 0.0,
            trades=len(trades),
            average_trade_pnl=average_trade,
        )

