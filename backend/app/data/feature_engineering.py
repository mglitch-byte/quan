from __future__ import annotations

from collections import deque

import numpy as np

from app.schemas.market import LiquidityWall, OrderBookDigest, OrderBookLevel, OrderBookSnapshot, OrderFlowFeatures

FEATURE_NAMES = [
    "obi",
    "spread_bps",
    "mean_flow",
    "trend_flow",
    "volatility",
    "momentum",
    "bid_wall_ratio",
    "ask_wall_ratio",
    "depth_pressure",
    "spoofing_score",
]


class OrderFlowFeatureEngine:
    def __init__(self, sequence_window: int = 32) -> None:
        self.sequence_window = sequence_window
        self.mid_history: deque[float] = deque(maxlen=sequence_window)
        self.obi_history: deque[float] = deque(maxlen=sequence_window)
        self.pressure_history: deque[float] = deque(maxlen=sequence_window)

    def update(self, snapshot: OrderBookSnapshot, spoofing_score: float) -> OrderFlowFeatures:
        top_levels = min(10, len(snapshot.bids), len(snapshot.asks))
        bid_depth = sum(level.quantity for level in snapshot.bids[:top_levels])
        ask_depth = sum(level.quantity for level in snapshot.asks[:top_levels])
        total_depth = bid_depth + ask_depth + 1e-9

        obi = (bid_depth - ask_depth) / total_depth
        depth_pressure = (
            sum(level.price * level.quantity for level in snapshot.bids[:5])
            - sum(level.price * level.quantity for level in snapshot.asks[:5])
        ) / (
            sum(level.price * level.quantity for level in snapshot.bids[:5] + snapshot.asks[:5]) + 1e-9
        )

        self.mid_history.append(snapshot.mid_price)
        self.obi_history.append(obi)
        self.pressure_history.append(depth_pressure)

        mid_array = np.array(self.mid_history, dtype=np.float64)
        obi_array = np.array(self.obi_history, dtype=np.float64)

        spread_bps = (snapshot.spread / (snapshot.mid_price + 1e-9)) * 10000.0
        mean_flow = float(obi_array.mean()) if len(obi_array) else 0.0
        trend_flow = self._trend(obi_array)
        volatility = self._volatility(mid_array)
        momentum = self._momentum(mid_array)

        bid_wall_ratio = self._wall_ratio(snapshot.bids[:10])
        ask_wall_ratio = self._wall_ratio(snapshot.asks[:10])

        return OrderFlowFeatures(
            obi=float(obi),
            spread_bps=float(spread_bps),
            mean_flow=float(mean_flow),
            trend_flow=float(trend_flow),
            volatility=float(volatility),
            momentum=float(momentum),
            bid_wall_ratio=float(bid_wall_ratio),
            ask_wall_ratio=float(ask_wall_ratio),
            depth_pressure=float(depth_pressure),
            spoofing_score=float(spoofing_score),
        )

    def feature_vector(self, features: OrderFlowFeatures) -> np.ndarray:
        return np.array(
            [
                features.obi,
                features.spread_bps / 10.0,
                features.mean_flow,
                features.trend_flow,
                features.volatility * 100.0,
                features.momentum,
                features.bid_wall_ratio,
                features.ask_wall_ratio,
                features.depth_pressure,
                features.spoofing_score,
            ],
            dtype=np.float32,
        )

    def build_digest(self, snapshot: OrderBookSnapshot, features: OrderFlowFeatures) -> OrderBookDigest:
        return OrderBookDigest(
            exchange=snapshot.exchange,
            symbol=snapshot.symbol,
            best_bid=snapshot.best_bid,
            best_ask=snapshot.best_ask,
            mid_price=snapshot.mid_price,
            spread_bps=features.spread_bps,
            bids=snapshot.bids[:8],
            asks=snapshot.asks[:8],
        )

    def extract_walls(self, snapshot: OrderBookSnapshot) -> list[LiquidityWall]:
        walls: list[LiquidityWall] = []
        for side, levels in (("bid", snapshot.bids[:10]), ("ask", snapshot.asks[:10])):
            quantities = np.array([level.quantity for level in levels], dtype=np.float64)
            if len(quantities) == 0:
                continue
            threshold = quantities.mean() + quantities.std()
            for level in levels:
                if level.quantity >= threshold:
                    walls.append(
                        LiquidityWall(
                            side=side,
                            price=level.price,
                            quantity=level.quantity,
                            notional=level.price * level.quantity,
                        )
                    )
        return walls

    def _volatility(self, prices: np.ndarray) -> float:
        if len(prices) < 3:
            return 0.0
        returns = np.diff(np.log(prices + 1e-9))
        return float(np.std(returns))

    def _momentum(self, prices: np.ndarray) -> float:
        if len(prices) < 3:
            return 0.0
        return float((prices[-1] - prices.mean()) / (prices.mean() + 1e-9))

    def _trend(self, values: np.ndarray) -> float:
        if len(values) < 3:
            return 0.0
        x_axis = np.arange(len(values), dtype=np.float64)
        slope = np.polyfit(x_axis, values, deg=1)[0]
        return float(slope)

    def _wall_ratio(self, levels: list[OrderBookLevel]) -> float:
        if not levels:
            return 0.0
        quantities = np.array([level.quantity for level in levels], dtype=np.float64)
        threshold = quantities.mean() + quantities.std()
        wall_total = float(quantities[quantities >= threshold].sum())
        return wall_total / float(quantities.sum() + 1e-9)
