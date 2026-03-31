from __future__ import annotations

from app.core.config import Settings
from app.execution.costs import ExecutionCostModel
from app.schemas.market import ArbitrageOpportunity, ExchangeQuote, OrderBookSnapshot


class ArbitrageEngine:
    def __init__(self, settings: Settings, cost_model: ExecutionCostModel) -> None:
        self.settings = settings
        self.cost_model = cost_model

    def detect(
        self,
        binance_snapshot: OrderBookSnapshot | None,
        kraken_quote: ExchangeQuote | None,
    ) -> list[ArbitrageOpportunity]:
        if binance_snapshot is None or kraken_quote is None:
            return []

        binance_mid = binance_snapshot.mid_price
        kraken_mid = kraken_quote.mid_price
        if not binance_mid or not kraken_mid:
            return []

        spread_value = kraken_mid - binance_mid
        gross_edge_bps = abs(spread_value) / binance_mid * 10000.0
        net_edge_bps = gross_edge_bps - self.cost_model.round_trip_cost_bps()
        if net_edge_bps < self.settings.min_arb_edge_bps:
            return []

        if binance_mid < kraken_mid:
            buy_exchange, sell_exchange = "binance", "kraken"
        else:
            buy_exchange, sell_exchange = "kraken", "binance"

        return [
            ArbitrageOpportunity(
                symbol=binance_snapshot.symbol,
                buy_exchange=buy_exchange,
                sell_exchange=sell_exchange,
                gross_edge_bps=gross_edge_bps,
                net_edge_bps=net_edge_bps,
                spread_value=spread_value,
                actionable=net_edge_bps >= self.settings.min_arb_edge_bps,
            )
        ]

