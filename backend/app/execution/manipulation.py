from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from app.core.config import Settings
from app.schemas.market import ArbitrageOpportunity, OrderBookSnapshot, OrderFlowFeatures, SpoofingEvent
from app.schemas.trading import SignalDecision


@dataclass
class _WallObservation:
    side: str
    price: float
    quantity: float
    first_seen_ts: float


class SpoofingDetector:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.active_walls: dict[str, _WallObservation] = {}
        self.recent_events: deque[SpoofingEvent] = deque(maxlen=32)

    def evaluate(self, snapshot: OrderBookSnapshot) -> tuple[float, list[SpoofingEvent]]:
        now = snapshot.timestamp.timestamp()
        current = self._extract_current_walls(snapshot)
        events: list[SpoofingEvent] = []

        for key, wall in current.items():
            if key not in self.active_walls:
                self.active_walls[key] = wall

        for key, observation in list(self.active_walls.items()):
            if key in current:
                continue
            age_seconds = now - observation.first_seen_ts
            distance = abs(snapshot.mid_price - observation.price) / (snapshot.mid_price + 1e-9)
            if age_seconds <= self.settings.spoofing_disappear_seconds and distance < 0.0025:
                severity = min((observation.price * observation.quantity) / self.settings.spoofing_wall_notional, 1.0)
                event = SpoofingEvent(
                    side=observation.side, price=observation.price, quantity=observation.quantity, severity=severity,
                    note="Liquidity wall appeared and disappeared without price follow-through",
                )
                self.recent_events.appendleft(event)
                events.append(event)
            if age_seconds > self.settings.spoofing_disappear_seconds * 2 or key not in current:
                self.active_walls.pop(key, None)

        score = sum(event.severity for event in list(self.recent_events)[:5]) if self.recent_events else 0.0
        return min(score / 3.0, 1.0), events

    def _extract_current_walls(self, snapshot: OrderBookSnapshot) -> dict[str, _WallObservation]:
        observations: dict[str, _WallObservation] = {}
        for side, levels in (("bid", snapshot.bids[:10]), ("ask", snapshot.asks[:10])):
            for level in levels:
                notional = level.price * level.quantity
                if notional >= self.settings.spoofing_wall_notional:
                    key = f"{side}:{round(level.price, 2)}"
                    observations[key] = _WallObservation(
                        side=side,
                        price=level.price,
                        quantity=level.quantity,
                        first_seen_ts=snapshot.timestamp.timestamp(),
                    )
        return observations


class ExecutionIntelligenceFilter:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def assess(
        self,
        features: OrderFlowFeatures,
        decision: SignalDecision,
        arbitrage: list[ArbitrageOpportunity] | None = None,
    ) -> tuple[bool, str | None, float]:
        if decision.signal == "hold":
            return False, "No actionable signal", 0.0

        penalties = 0.0
        reasons: list[str] = []

        if decision.confidence < self.settings.min_signal_confidence:
            penalties += 0.45
            reasons.append("Model confidence below threshold")
        if features.spoofing_score > 0.45:
            penalties += 0.35
            reasons.append("Elevated spoofing risk")
        if features.spread_bps > 10.0:
            penalties += 0.25
            reasons.append("Spread too wide")
        if abs(features.depth_pressure) < 0.02 and not arbitrage:
            penalties += 0.15
            reasons.append("Weak depth conviction")

        trust = max(0.0, 1.0 - penalties)
        allowed = trust >= 0.35
        return allowed, "; ".join(reasons) if reasons else None, trust
