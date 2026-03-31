from __future__ import annotations

from dataclasses import dataclass

from app.core.config import Settings


@dataclass
class AppContainer:
    settings: Settings
    auth_service: object | None = None
    state_store: object | None = None
    dashboard_hub: object | None = None
    monitoring: object | None = None
    runtime: object | None = None
    backtester: object | None = None
    optimizer: object | None = None
