from __future__ import annotations

from prometheus_client import Counter, Gauge, Histogram


class MonitoringService:
    def __init__(self) -> None:
        self.market_ticks = Counter("quant_market_ticks_total", "Market updates processed")
        self.trade_count = Counter("quant_trades_total", "Trades executed", ["venue", "side"])
        self.equity_gauge = Gauge("quant_equity", "Current equity")
        self.signal_confidence = Gauge("quant_signal_confidence", "Current signal confidence")
        self.loop_latency = Histogram("quant_runtime_loop_seconds", "Trading loop latency")

    def record_tick(self, equity: float, confidence: float) -> None:
        self.market_ticks.inc()
        self.equity_gauge.set(equity)
        self.signal_confidence.set(confidence)

    def record_trade(self, venue: str, side: str) -> None:
        self.trade_count.labels(venue=venue, side=side).inc()

