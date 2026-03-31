from __future__ import annotations

import math
import random

from app.schemas.market import ExchangeQuote, OrderBookLevel, OrderBookSnapshot


class SyntheticMarketGenerator:
    def __init__(self, symbol: str, start_price: float = 67000.0, depth_levels: int = 20) -> None:
        self.symbol = symbol
        self.price = start_price
        self.depth_levels = depth_levels
        self.sequence = 0

    async def next_binance_snapshot(self) -> OrderBookSnapshot:
        self.sequence += 1

        cyclical_drift = math.sin(self.sequence / 15.0) * 0.0005
        shock = random.gauss(0.0, 0.0009)
        self.price *= 1 + cyclical_drift + shock

        spread = max(self.price * 0.00003, 0.75)
        spoof_phase = self.sequence % 42
        wall_scale = 7.5 if spoof_phase in {10, 11, 12} else 1.0

        bids: list[OrderBookLevel] = []
        asks: list[OrderBookLevel] = []
        for level in range(self.depth_levels):
            distance = (spread / 2.0) + (level * self.price * 0.00005)
            bid_price = self.price - distance
            ask_price = self.price + distance

            base_qty = random.uniform(0.08, 0.35) * (1.0 + level * 0.12)
            bid_qty = base_qty * (1.15 if spoof_phase in {10, 11, 12} and level == 2 else 1.0)
            ask_qty = base_qty * (1.15 if spoof_phase in {24, 25, 26} and level == 3 else 1.0)

            if level in {2, 3}:
                bid_qty *= wall_scale if spoof_phase in {10, 11, 12} else 1.0
                ask_qty *= wall_scale if spoof_phase in {24, 25, 26} else 1.0

            bids.append(OrderBookLevel(price=round(bid_price, 2), quantity=round(bid_qty, 5)))
            asks.append(OrderBookLevel(price=round(ask_price, 2), quantity=round(ask_qty, 5)))

        return OrderBookSnapshot(
            exchange="binance",
            symbol=self.symbol,
            bids=bids,
            asks=asks,
            sequence=self.sequence,
        )

    async def next_kraken_quote(self) -> ExchangeQuote:
        divergence = math.sin(self.sequence / 11.0) * 0.0009 + random.gauss(0.0, 0.00025)
        kraken_mid = self.price * (1 + divergence)
        spread = max(kraken_mid * 0.000035, 0.9)
        return ExchangeQuote(
            exchange="kraken",
            symbol=self.symbol,
            bid=round(kraken_mid - spread / 2.0, 2),
            ask=round(kraken_mid + spread / 2.0, 2),
            last=round(kraken_mid, 2),
        )

