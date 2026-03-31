from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator

import aiohttp

from app.schemas.market import ExchangeQuote


class KrakenTickerStream:
    REST_URL = "https://api.kraken.com/0/public/Ticker"

    def __init__(self, session: aiohttp.ClientSession, symbol: str) -> None:
        self.session = session
        self.symbol = symbol.upper()

    async def fetch_once(self) -> ExchangeQuote:
        async with self.session.get(self.REST_URL, params={"pair": self.symbol}, timeout=10) as response:
            payload = await response.json()
        errors = payload.get("error", [])
        if errors:
            raise RuntimeError(f"Kraken ticker error: {errors}")
        result = next(iter(payload["result"].values()))
        bid = float(result["b"][0])
        ask = float(result["a"][0])
        last = float(result["c"][0])
        return ExchangeQuote(exchange="kraken", symbol=self.symbol, bid=bid, ask=ask, last=last)

    async def stream(self, interval_seconds: float = 1.0) -> AsyncIterator[ExchangeQuote]:
        while True:
            yield await self.fetch_once()
            await asyncio.sleep(interval_seconds)

