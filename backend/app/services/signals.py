from __future__ import annotations

from collections import deque
from pathlib import Path

import numpy as np
import torch

from app.core.config import Settings
from app.data.feature_engineering import FEATURE_NAMES
from app.models.feature_importance import FeatureImportanceAnalyzer
from app.models.hybrid import HybridSequenceModel
from app.models.rl_agent import QLearningAgent
from app.schemas.market import ArbitrageOpportunity, OrderFlowFeatures
from app.schemas.trading import SignalDecision


class SignalEngine:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.sequence: deque[np.ndarray] = deque(maxlen=settings.sequence_window)
        self.model = HybridSequenceModel(input_dim=len(FEATURE_NAMES))
        self.model.eval()
        self.model_loaded = False
        self.rl_agent = QLearningAgent()
        self.importance = FeatureImportanceAnalyzer(FEATURE_NAMES)
        self.pending_state: tuple[int, ...] | None = None
        self.pending_action: str | None = None
        self._load_checkpoint()

    def generate_decision(
        self,
        features: OrderFlowFeatures,
        arbitrage: list[ArbitrageOpportunity] | None = None,
    ) -> tuple[SignalDecision, dict[str, float]]:
        vector = self._vectorize(features)
        self.sequence.append(vector)

        arbitrage_edge = max((opportunity.net_edge_bps for opportunity in arbitrage or []), default=0.0)
        heuristic_score = self._heuristic_score(features, arbitrage_edge)
        model_score = self._model_score() if self.model_loaded else 0.0

        rl_action, value_gap = self.rl_agent.act(features)
        combined_score = heuristic_score * 0.7 + model_score * 0.3 if self.model_loaded else heuristic_score

        if rl_action == "buy":
            combined_score += min(value_gap, 0.2) * 0.3 + 0.02
        elif rl_action == "sell":
            combined_score -= min(value_gap, 0.2) * 0.3 + 0.02

        confidence = min(1.0, max(abs(heuristic_score), abs(model_score), abs(combined_score)) * 1.4 + value_gap * 0.2)
        signal = "hold"
        if combined_score > self.settings.signal_threshold:
            signal = "buy"
        elif combined_score < -self.settings.signal_threshold:
            signal = "sell"

        rationale = self._build_rationale(features, arbitrage_edge, signal)
        importance = self._feature_importance()

        self.pending_state = self.rl_agent.discretize(features)
        self.pending_action = rl_action

        return (
            SignalDecision(
                signal=signal,
                confidence=confidence,
                model_score=model_score,
                heuristic_score=heuristic_score,
                combined_score=combined_score,
                rl_action=rl_action,
                expected_edge_bps=abs(combined_score) * 20.0 + arbitrage_edge,
                rationale=rationale,
            ),
            importance,
        )

    def observe_reward(self, reward: float, next_features: OrderFlowFeatures) -> None:
        if self.pending_state is None or self.pending_action is None:
            return
        next_state = self.rl_agent.discretize(next_features)
        self.rl_agent.update(self.pending_state, self.pending_action, reward, next_state)
        self.pending_state = next_state

    def _vectorize(self, features: OrderFlowFeatures) -> np.ndarray:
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

    def _heuristic_score(self, features: OrderFlowFeatures, arbitrage_edge: float) -> float:
        return float(
            0.35 * features.obi
            + 0.15 * features.trend_flow
            + 0.12 * features.momentum * 100.0
            + 0.10 * features.depth_pressure
            + 0.08 * (features.bid_wall_ratio - features.ask_wall_ratio)
            + 0.02 * arbitrage_edge
            - 0.11 * (features.spread_bps / 10.0)
            - 0.25 * features.spoofing_score
        )

    def _model_score(self) -> float:
        if len(self.sequence) < max(8, self.settings.sequence_window // 2):
            return 0.0
        sequence = np.stack(self.sequence).astype(np.float32)
        with torch.no_grad():
            tensor = torch.from_numpy(sequence).unsqueeze(0)
            logits, risk_score = self.model(tensor)
            probabilities = torch.softmax(logits, dim=-1)[0].cpu().numpy()
        directional_edge = float(probabilities[0] - probabilities[1])
        return directional_edge * (1.0 - float(risk_score.item()) * 0.4)

    def _feature_importance(self) -> dict[str, float]:
        if len(self.sequence) < max(8, self.settings.sequence_window // 2):
            return {}
        sequence = np.stack(self.sequence).astype(np.float32)
        return self.importance.permutation_importance(sequence, self._sequence_score)

    def _sequence_score(self, sequence: np.ndarray) -> float:
        if self.model_loaded:
            with torch.no_grad():
                tensor = torch.from_numpy(sequence).unsqueeze(0)
                logits, risk_score = self.model(tensor)
                probabilities = torch.softmax(logits, dim=-1)[0].cpu().numpy()
            return float(probabilities[0] - probabilities[1]) * (1.0 - float(risk_score.item()) * 0.4)
        latest = sequence[-1]
        return float(latest[0] + latest[2] + latest[5] + latest[8] - latest[1] - latest[9])

    def _build_rationale(self, features: OrderFlowFeatures, arbitrage_edge: float, signal: str) -> list[str]:
        rationale: list[str] = []
        if abs(features.obi) > 0.2:
            rationale.append(f"OBI {features.obi:+.2f} favors {signal}")
        if abs(features.depth_pressure) > 0.05:
            rationale.append(f"Depth pressure {features.depth_pressure:+.2f} confirms flow")
        if arbitrage_edge > 0:
            rationale.append(f"Cross-exchange edge {arbitrage_edge:.2f} bps detected")
        if features.spoofing_score > 0.3:
            rationale.append("Spoofing detector reduced aggression")
        return rationale or ["Signal generated from blended microstructure features"]

    def _load_checkpoint(self) -> None:
        if not self.settings.model_checkpoint:
            return
        checkpoint = Path(self.settings.model_checkpoint)
        if not checkpoint.exists():
            return
        state_dict = torch.load(checkpoint, map_location="cpu")
        self.model.load_state_dict(state_dict)
        self.model.eval()
        self.model_loaded = True
