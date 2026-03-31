from __future__ import annotations

from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from app.models.hybrid import HybridSequenceModel


class SequenceTrainer:
    def __init__(self, input_dim: int = 10, device: str | None = None) -> None:
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.model = HybridSequenceModel(input_dim=input_dim).to(self.device)
        self.loss_fn = nn.CrossEntropyLoss()

    def fit(
        self,
        sequences: np.ndarray,
        labels: np.ndarray,
        epochs: int = 5,
        batch_size: int = 32,
        learning_rate: float = 1e-3,
    ) -> dict[str, float]:
        dataset = TensorDataset(
            torch.from_numpy(sequences).float(),
            torch.from_numpy(labels).long(),
        )
        loader = DataLoader(dataset, batch_size=batch_size, shuffle=True)
        optimizer = torch.optim.AdamW(self.model.parameters(), lr=learning_rate)

        last_loss = 0.0
        self.model.train()
        for _ in range(epochs):
            for batch_x, batch_y in loader:
                batch_x = batch_x.to(self.device)
                batch_y = batch_y.to(self.device)
                optimizer.zero_grad()
                logits, _risk = self.model(batch_x)
                loss = self.loss_fn(logits, batch_y)
                loss.backward()
                optimizer.step()
                last_loss = float(loss.item())

        self.model.eval()
        return {"loss": last_loss}

    def save(self, path: str | Path) -> None:
        torch.save(self.model.state_dict(), Path(path))
