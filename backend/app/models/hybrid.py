from __future__ import annotations

import torch
from torch import nn


class HybridSequenceModel(nn.Module):
    def __init__(
        self,
        input_dim: int = 10,
        hidden_dim: int = 64,
        transformer_layers: int = 2,
        attention_heads: int = 4,
        dropout: float = 0.1,
    ) -> None:
        super().__init__()
        self.input_norm = nn.LayerNorm(input_dim)
        self.input_projection = nn.Linear(input_dim, hidden_dim)
        self.lstm = nn.LSTM(
            input_size=hidden_dim,
            hidden_size=hidden_dim,
            num_layers=1,
            batch_first=True,
            bidirectional=True,
        )
        encoder_layer = nn.TransformerEncoderLayer(
            d_model=hidden_dim * 2,
            nhead=attention_heads,
            dim_feedforward=hidden_dim * 4,
            batch_first=True,
            dropout=dropout,
            activation="gelu",
        )
        self.transformer = nn.TransformerEncoder(encoder_layer, num_layers=transformer_layers)
        self.attention = nn.Linear(hidden_dim * 2, 1)
        self.signal_head = nn.Sequential(
            nn.LayerNorm(hidden_dim * 2),
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, 3),
        )
        self.risk_head = nn.Sequential(
            nn.LayerNorm(hidden_dim * 2),
            nn.Linear(hidden_dim * 2, hidden_dim // 2),
            nn.GELU(),
            nn.Linear(hidden_dim // 2, 1),
            nn.Sigmoid(),
        )

    def forward(self, sequence: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        x = self.input_norm(sequence)
        x = self.input_projection(x)
        lstm_output, _ = self.lstm(x)
        transformed = self.transformer(lstm_output)
        attention_weights = torch.softmax(self.attention(transformed).squeeze(-1), dim=-1)
        pooled = torch.sum(transformed * attention_weights.unsqueeze(-1), dim=1)
        return self.signal_head(pooled), self.risk_head(pooled).squeeze(-1)

