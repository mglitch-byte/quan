from __future__ import annotations

import math
from uuid import uuid4

from app.core.config import Settings
from app.execution.binance_client import BinanceTradingClient
from app.execution.costs import ExecutionCostModel
from app.risk.manager import RiskManager
from app.schemas.market import OrderBookSnapshot, OrderFlowFeatures
from app.schemas.trading import PortfolioSnapshot, PositionState, SignalDecision, TradeRecord


class ExecutionEngine:
    def __init__(
        self,
        settings: Settings,
        cost_model: ExecutionCostModel,
        risk_manager: RiskManager,
        live_client: BinanceTradingClient | None = None,
    ) -> None:
        self.settings = settings
        self.cost_model = cost_model
        self.risk_manager = risk_manager
        self.live_client = live_client

        self.realized_pnl = 0.0
        self.fees_paid = 0.0
        self.position_qty = 0.0
        self.avg_entry_price = 0.0
        self.mark_price = settings.start_price

    def mark_to_market(self, price: float) -> PortfolioSnapshot:
        self.mark_price = price or self.mark_price
        unrealized_pnl = self.position_qty * (self.mark_price - self.avg_entry_price)
        position = PositionState(
            side="long" if self.position_qty > 0 else "short" if self.position_qty < 0 else "flat",
            quantity=abs(self.position_qty),
            avg_entry_price=self.avg_entry_price if self.position_qty else 0.0,
            mark_price=self.mark_price,
            unrealized_pnl=unrealized_pnl,
        )
        equity = self.settings.starting_balance + self.realized_pnl + unrealized_pnl - self.fees_paid
        return PortfolioSnapshot(
            starting_balance=self.settings.starting_balance,
            equity=equity,
            realized_pnl=self.realized_pnl,
            unrealized_pnl=unrealized_pnl,
            fees_paid=self.fees_paid,
            daily_pnl=equity - self.settings.starting_balance,
            position=position,
        )

    async def execute_signal(
        self,
        decision: SignalDecision,
        snapshot: OrderBookSnapshot,
        features: OrderFlowFeatures,
    ) -> TradeRecord | None:
        portfolio = self.mark_to_market(snapshot.mid_price)
        if not decision.execution_allowed or decision.signal == "hold":
            return None

        quantity = self.risk_manager.position_size(portfolio.equity, snapshot.mid_price, features.volatility)
        if quantity <= 0:
            return None

        notional = quantity * snapshot.mid_price
        allowed, reason = self.risk_manager.allow_trade(portfolio, notional)
        if not allowed:
            decision.execution_allowed = False
            decision.blocked_reason = reason
            return None

        side = decision.signal
        venue = "paper" if self.settings.paper_trading or self.settings.demo_mode else "binance"

        if venue == "paper":
            fill_price, slippage_bps = self.cost_model.estimate_fill_price(
                snapshot=snapshot,
                side=side,
                quantity=quantity,
                volatility=features.volatility,
                spoofing_score=features.spoofing_score,
            )
        else:
            response = await self.live_client.place_market_order(snapshot.symbol, side, quantity)
            fill_price = float(response["fills"][0]["price"]) if response.get("fills") else snapshot.mid_price
            slippage_bps = self.settings.slippage_bps

        notional = quantity * fill_price
        fees = self.cost_model.fees(notional)
        realized = self._apply_fill(side, quantity, fill_price, fees)

        return TradeRecord(
            trade_id=str(uuid4()),
            venue=venue,
            symbol=snapshot.symbol,
            side=side,
            quantity=quantity,
            fill_price=fill_price,
            notional=notional,
            fees=fees,
            slippage_bps=slippage_bps,
            signal=decision.signal,
            confidence=decision.confidence,
            realized_pnl=realized,
            reason=decision.blocked_reason or ", ".join(decision.rationale) or "Signal execution",
        )

    async def flatten(self, snapshot: OrderBookSnapshot, reason: str) -> TradeRecord | None:
        if math.isclose(self.position_qty, 0.0, abs_tol=1e-9):
            return None

        side = "sell" if self.position_qty > 0 else "buy"
        quantity = abs(self.position_qty)
        fill_price, slippage_bps = self.cost_model.estimate_fill_price(snapshot, side, quantity, 0.0, 0.0)
        notional = quantity * fill_price
        fees = self.cost_model.fees(notional)
        realized = self._apply_fill(side, quantity, fill_price, fees)
        return TradeRecord(
            trade_id=str(uuid4()),
            venue="paper" if self.settings.paper_trading or self.settings.demo_mode else "binance",
            symbol=snapshot.symbol,
            side=side,
            quantity=quantity,
            fill_price=fill_price,
            notional=notional,
            fees=fees,
            slippage_bps=slippage_bps,
            signal="hold",
            confidence=1.0,
            realized_pnl=realized,
            reason=reason,
        )

    def _apply_fill(self, side: str, quantity: float, fill_price: float, fees: float) -> float:
        signed_quantity = quantity if side == "buy" else -quantity
        realized = 0.0

        if math.isclose(self.position_qty, 0.0, abs_tol=1e-9):
            self.position_qty = signed_quantity
            self.avg_entry_price = fill_price
        elif self.position_qty * signed_quantity > 0:
            total_qty = abs(self.position_qty) + abs(signed_quantity)
            weighted_cost = abs(self.position_qty) * self.avg_entry_price + abs(signed_quantity) * fill_price
            self.position_qty += signed_quantity
            self.avg_entry_price = weighted_cost / total_qty
        else:
            closing_qty = min(abs(self.position_qty), abs(signed_quantity))
            realized = closing_qty * (fill_price - self.avg_entry_price) * (1 if self.position_qty > 0 else -1)
            remaining = self.position_qty + signed_quantity

            if math.isclose(remaining, 0.0, abs_tol=1e-9):
                self.position_qty = 0.0
                self.avg_entry_price = 0.0
            elif self.position_qty * remaining > 0:
                self.position_qty = remaining
            else:
                self.position_qty = remaining
                self.avg_entry_price = fill_price

        self.realized_pnl += realized
        self.fees_paid += fees
        return realized
