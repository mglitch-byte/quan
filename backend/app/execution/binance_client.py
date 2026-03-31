from __future__ import annotations

import hashlib
import hmac
import time
from urllib.parse import urlencode

import aiohttp

from app.core.config import Settings


class BinanceTradingClient:
    def __init__(self, session: aiohttp.ClientSession, settings: Settings) -> None:
        self.session = session
        self.settings = settings
        self.base_url = "https://testnet.binance.vision" if settings.binance_testnet else "https://api.binance.com"

    def _sign(self, params: dict[str, str | int | float]) -> str:
        query = urlencode(params)
        return hmac.new(
            self.settings.binance_api_secret.encode("utf-8"),
            query.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    async def place_market_order(self, symbol: str, side: str, quantity: float) -> dict:
        if not self.settings.binance_api_key or not self.settings.binance_api_secret:
            raise RuntimeError("Binance credentials are required for live execution")

        params: dict[str, str | int | float] = {
            "symbol": symbol.upper(),
            "side": side.upper(),
            "type": "MARKET",
            "quantity": f"{quantity:.6f}",
            "timestamp": int(time.time() * 1000),
            "recvWindow": 5000,
        }
        params["signature"] = self._sign(params)
        headers = {"X-MBX-APIKEY": self.settings.binance_api_key}

        async with self.session.post(
            f"{self.base_url}/api/v3/order",
            params=params,
            headers=headers,
            timeout=10,
        ) as response:
            payload = await response.json()
        if response.status >= 400:
            raise RuntimeError(f"Binance order rejected: {payload}")
        return payload

