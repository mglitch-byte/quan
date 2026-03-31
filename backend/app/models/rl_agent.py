from __future__ import annotations

from collections import defaultdict
import random

import numpy as np

from app.schemas.market import OrderFlowFeatures


class QLearningAgent:
    def __init__(
        self,
        actions: tuple[str, ...] = ("buy", "sell", "hold"),
        alpha: float = 0.15,
        gamma: float = 0.92,
        epsilon: float = 0.06,
    ) -> None:
        self.actions = actions
        self.alpha = alpha
        self.gamma = gamma
        self.epsilon = epsilon
        self.q_table: defaultdict[tuple[int, ...], np.ndarray] = defaultdict(
            lambda: np.zeros(len(actions), dtype=np.float32)
        )

    def discretize(self, features: OrderFlowFeatures) -> tuple[int, ...]:
        return (
            int(np.digitize(features.obi, [-0.45, -0.15, 0.15, 0.45])),
            int(np.digitize(features.spread_bps, [2.0, 6.0, 12.0, 20.0])),
            int(np.digitize(features.momentum, [-0.001, -0.0002, 0.0002, 0.001])),
            int(np.digitize(features.volatility, [0.0002, 0.0006, 0.001, 0.002])),
            int(np.digitize(features.spoofing_score, [0.2, 0.4, 0.6, 0.8])),
        )

    def act(self, features: OrderFlowFeatures) -> tuple[str, float]:
        state = self.discretize(features)
        q_values = self.q_table[state]
        if random.random() < self.epsilon:
            action_index = random.randrange(len(self.actions))
        else:
            action_index = int(np.argmax(q_values))
        sorted_values = np.sort(q_values)
        gap = float(sorted_values[-1] - sorted_values[-2]) if len(sorted_values) > 1 else 0.0
        return self.actions[action_index], gap

    def update(self, state: tuple[int, ...], action: str, reward: float, next_state: tuple[int, ...]) -> None:
        action_index = self.actions.index(action)
        current = self.q_table[state][action_index]
        next_best = float(np.max(self.q_table[next_state]))
        target = reward + self.gamma * next_best
        self.q_table[state][action_index] = current + self.alpha * (target - current)

