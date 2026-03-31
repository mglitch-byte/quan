from __future__ import annotations

import asyncio
import logging
import time

import aiohttp

from app.core.config import Settings
from app.core.recovery import supervise_forever
from app.data.binance_stream import BinanceDepthStream
from app.data.feature_engineering import OrderFlowFeatureEngine
from app.data.kraken_stream import KrakenTickerStream
from app.data.synthetic import SyntheticMarketGenerator
from app.execution.binance_client import BinanceTradingClient
from app.execution.costs import ExecutionCostModel
from app.execution.engine import ExecutionEngine
from app.execution.manipulation import ExecutionIntelligenceFilter, SpoofingDetector
from app.risk.manager import RiskManager
from app.services.arbitrage import ArbitrageEngine
from app.services.dashboard_stream import DashboardHub
from app.services.market_state import MarketStateStore
from app.services.monitoring import MonitoringService
from app.services.signals import SignalEngine


class TradingRuntime:
    def __init__(
        self,
        settings: Settings,
        state_store: MarketStateStore,
        dashboard_hub: DashboardHub,
        monitoring: MonitoringService,
    ) -> None:
        self.settings = settings
        self.state_store = state_store
        self.dashboard_hub = dashboard_hub
        self.monitoring = monitoring
        self.logger = logging.getLogger("app.runtime")

        self.session: aiohttp.ClientSession | None = None
        self.synthetic_feed = SyntheticMarketGenerator(
            symbol=settings.symbol,
            start_price=settings.start_price,
            depth_levels=settings.binance_depth_levels,
        )
        self.feature_engine = OrderFlowFeatureEngine(settings.sequence_window)
        self.spoofing_detector = SpoofingDetector(settings)
        self.cost_model = ExecutionCostModel(settings)
        self.risk_manager = RiskManager(settings)
        self.live_client: BinanceTradingClient | None = None
        self.execution_engine: ExecutionEngine | None = None
        self.execution_filter = ExecutionIntelligenceFilter(settings)
        self.arbitrage_engine = ArbitrageEngine(settings, self.cost_model)
        self.signal_engine = SignalEngine(settings)

        self.running = False
        self.tasks: list[asyncio.Task] = []
        self.latest_snapshot = None
        self.latest_kraken = None
        self.last_equity = settings.starting_balance

    async def open(self) -> None:
        if self.session is None:
            self.session = aiohttp.ClientSession()
            self.live_client = BinanceTradingClient(self.session, self.settings)
            self.execution_engine = ExecutionEngine(self.settings, self.cost_model, self.risk_manager, self.live_client)

    async def start(self) -> None:
        if self.running:
            return
        await self.open()
        self.running = True
        await self.state_store.set_status("running")
        self.tasks = [
            asyncio.create_task(supervise_forever("market-feed", self._market_feed_loop, self.logger)),
            asyncio.create_task(supervise_forever("kraken-feed", self._kraken_loop, self.logger)),
            asyncio.create_task(supervise_forever("trading-loop", self._trading_loop, self.logger)),
        ]

    async def stop(self) -> None:
        self.running = False
        for task in self.tasks:
            task.cancel()
        if self.tasks:
            await asyncio.gather(*self.tasks, return_exceptions=True)
        self.tasks.clear()
        await self.state_store.set_status("stopped")

    async def shutdown(self) -> None:
        await self.stop()
        if self.session is not None:
            await self.session.close()
            self.session = None

    def engage_kill_switch(self, reason: str) -> None:
        self.risk_manager.engage_kill_switch(reason)

    def reset_kill_switch(self) -> None:
        if self.execution_engine is not None and self.latest_snapshot is not None:
            equity = self.execution_engine.mark_to_market(self.latest_snapshot.mid_price).equity
        else:
            equity = self.settings.starting_balance
        self.risk_manager.reset_kill_switch(equity)

    async def _market_feed_loop(self) -> None:
        if self.settings.demo_mode:
            while self.running:
                self.latest_snapshot = await self.synthetic_feed.next_binance_snapshot()
                await asyncio.sleep(self.settings.market_poll_interval)
            return

        assert self.session is not None
        stream = BinanceDepthStream(self.session, self.settings.symbol, self.settings.binance_depth_levels)
        async for snapshot in stream.stream():
            if not self.running:
                break
            self.latest_snapshot = snapshot

    async def _kraken_loop(self) -> None:
        if self.settings.demo_mode:
            while self.running:
                self.latest_kraken = await self.synthetic_feed.next_kraken_quote()
                await asyncio.sleep(self.settings.kraken_poll_interval)
            return

        assert self.session is not None
        stream = KrakenTickerStream(self.session, self.settings.kraken_symbol)
        async for quote in stream.stream(self.settings.kraken_poll_interval):
            if not self.running:
                break
            self.latest_kraken = quote

    async def _trading_loop(self) -> None:
        assert self.execution_engine is not None
        while self.running:
            if self.latest_snapshot is None:
                await asyncio.sleep(0.1)
                continue

            loop_started = time.perf_counter()
            snapshot = self.latest_snapshot
            spoofing_score, spoofing_events = self.spoofing_detector.evaluate(snapshot)
            features = self.feature_engine.update(snapshot, spoofing_score)
            arbitrage = self.arbitrage_engine.detect(snapshot, self.latest_kraken)
            decision, importance = self.signal_engine.generate_decision(features, arbitrage)
            allowed, blocked_reason, trust = self.execution_filter.assess(features, decision, arbitrage)
            decision.execution_allowed = allowed
            decision.blocked_reason = blocked_reason
            decision.execution_trust = trust

            trade = await self.execution_engine.execute_signal(decision, snapshot, features)
            portfolio = self.execution_engine.mark_to_market(snapshot.mid_price)
            risk = self.risk_manager.update(portfolio)
            if risk.kill_switch and portfolio.position.quantity > 0:
                flatten_trade = await self.execution_engine.flatten(snapshot, "Risk kill switch flatten")
                trade = flatten_trade or trade
                portfolio = self.execution_engine.mark_to_market(snapshot.mid_price)
                risk = self.risk_manager.update(portfolio)

            reward = portfolio.equity - self.last_equity
            self.last_equity = portfolio.equity
            self.signal_engine.observe_reward(reward, features)

            dashboard_snapshot = await self.state_store.update_runtime(
                portfolio=portfolio,
                risk=risk,
                signal=decision,
                orderflow=features,
                orderbook=self.feature_engine.build_digest(snapshot, features),
                feature_importance=importance,
                arbitrage=arbitrage,
                spoofing_events=spoofing_events,
                trade=trade,
            )
            self.monitoring.record_tick(portfolio.equity, decision.confidence)
            if trade is not None:
                self.monitoring.record_trade(trade.venue, trade.side)
            await self.dashboard_hub.broadcast(dashboard_snapshot)

            latency = time.perf_counter() - loop_started
            self.monitoring.loop_latency.observe(latency)
            await asyncio.sleep(self.settings.trading_loop_interval)
