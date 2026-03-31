from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class OrderBookLevel(BaseModel):
    price: float
    quantity: float


class LiquidityWall(BaseModel):
    side: Literal["bid", "ask"]
    price: float
    quantity: float
    notional: float


class OrderBookSnapshot(BaseModel):
    exchange: str
    symbol: str
    bids: list[OrderBookLevel]
    asks: list[OrderBookLevel]
    timestamp: datetime = Field(default_factory=utc_now)
    sequence: int = 0

    @property
    def best_bid(self) -> float:
        return self.bids[0].price if self.bids else 0.0

    @property
    def best_ask(self) -> float:
        return self.asks[0].price if self.asks else 0.0

    @property
    def mid_price(self) -> float:
        if not self.best_bid or not self.best_ask:
            return 0.0
        return (self.best_bid + self.best_ask) / 2.0

    @property
    def spread(self) -> float:
        return max(self.best_ask - self.best_bid, 0.0)


class ExchangeQuote(BaseModel):
    exchange: str
    symbol: str
    bid: float
    ask: float
    last: float
    timestamp: datetime = Field(default_factory=utc_now)

    @property
    def mid_price(self) -> float:
        return (self.bid + self.ask) / 2.0 if self.bid and self.ask else self.last


class OrderFlowFeatures(BaseModel):
    timestamp: datetime = Field(default_factory=utc_now)
    obi: float
    spread_bps: float
    mean_flow: float
    trend_flow: float
    volatility: float
    momentum: float
    bid_wall_ratio: float
    ask_wall_ratio: float
    depth_pressure: float
    spoofing_score: float


class SpoofingEvent(BaseModel):
    timestamp: datetime = Field(default_factory=utc_now)
    side: Literal["bid", "ask"]
    price: float
    quantity: float
    severity: float
    note: str


class ArbitrageOpportunity(BaseModel):
    timestamp: datetime = Field(default_factory=utc_now)
    symbol: str
    buy_exchange: str
    sell_exchange: str
    gross_edge_bps: float
    net_edge_bps: float
    spread_value: float
    actionable: bool


class OrderBookDigest(BaseModel):
    exchange: str
    symbol: str
    best_bid: float
    best_ask: float
    mid_price: float
    spread_bps: float
    bids: list[OrderBookLevel]
    asks: list[OrderBookLevel]

