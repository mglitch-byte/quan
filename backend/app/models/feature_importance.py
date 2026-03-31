from __future__ import annotations

from collections.abc import Callable

import numpy as np


class FeatureImportanceAnalyzer:
    def __init__(self, feature_names: list[str]) -> None:
        self.feature_names = feature_names

    def permutation_importance(
        self,
        sequence: np.ndarray,
        scorer: Callable[[np.ndarray], float],
        repeats: int = 3,
    ) -> dict[str, float]:
        if len(sequence) < 4:
            return {}

        baseline = scorer(sequence)
        raw_scores: dict[str, float] = {}

        for index, feature_name in enumerate(self.feature_names):
            deltas = []
            for _ in range(repeats):
                perturbed = sequence.copy()
                np.random.shuffle(perturbed[:, index])
                deltas.append(abs(baseline - scorer(perturbed)))
            raw_scores[feature_name] = float(np.mean(deltas))

        total = sum(raw_scores.values()) + 1e-9
        return {name: value / total for name, value in raw_scores.items()}

