from __future__ import annotations

import json
from collections.abc import AsyncIterator

import aiohttp

from app.schemas.market import OrderBookLevel, OrderBookSnapshot


class BinanceDepthStream:
    def __init__(self, session: aiohttp.ClientSession, symbol: str, depth_levels: int = 20) -> None:
        self.session = session
        self.symbol = symbol.lower()
        self.depth_levels = depth_levels
        self.url = f"wss://stream.binance.com:9443/ws/{self.symbol}@depth{depth_levels}@100ms"

    async def stream(self) -> AsyncIterator[OrderBookSnapshot]:
        async with self.session.ws_connect(self.url, heartbeat=20) as websocket:
            async for message in websocket:
                if message.type != aiohttp.WSMsgType.TEXT:
                    continue
                payload = json.loads(message.data)
                yield self._parse_snapshot(payload)

    def _parse_snapshot(self, payload: dict) -> OrderBookSnapshot:
        bids = [
            OrderBookLevel(price=float(price), quantity=float(quantity))
            for price, quantity in payload.get("b", [])[: self.depth_levels]
        ]
        asks = [
            OrderBookLevel(price=float(price), quantity=float(quantity))
            for price, quantity in payload.get("a", [])[: self.depth_levels]
        ]
        return OrderBookSnapshot(
            exchange="binance",
            symbol=payload.get("s", self.symbol.upper()),
            bids=bids,
            asks=asks,
            sequence=int(payload.get("u", 0)),
        )

