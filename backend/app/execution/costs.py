from __future__ import annotations

from app.core.config import Settings
from app.schemas.market import OrderBookSnapshot


class ExecutionCostModel:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def estimate_fill_price(
        self,
        snapshot: OrderBookSnapshot,
        side: str,
        quantity: float,
        volatility: float,
        spoofing_score: float,
    ) -> tuple[float, float]:
        depth = sum(level.quantity for level in (snapshot.asks[:5] if side == "buy" else snapshot.bids[:5])) + 1e-9
        depth_factor = min(quantity / depth, 1.5)
        volatility_factor = min(volatility * 2000.0, 3.0)
        spoof_factor = min(spoofing_score * 2.0, 2.0)
        slippage_bps = self.settings.slippage_bps * (1.0 + depth_factor + volatility_factor + spoof_factor)

        half_spread = snapshot.spread / 2.0
        spread_impact = half_spread + (snapshot.mid_price * slippage_bps / 10000.0)
        fill_price = snapshot.mid_price + spread_impact if side == "buy" else snapshot.mid_price - spread_impact
        return fill_price, slippage_bps

    def fees(self, notional: float, taker: bool = True) -> float:
        fee_bps = self.settings.taker_fee_bps if taker else self.settings.maker_fee_bps
        return notional * fee_bps / 10000.0

    def round_trip_cost_bps(self) -> float:
        return self.settings.taker_fee_bps * 2.0 + self.settings.slippage_bps * 2.0

