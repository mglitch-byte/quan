from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    app_name: str = "Quant Microstructure AI"
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    data_dir: str = "./data"

    demo_mode: bool = True
    auto_start: bool = True
    paper_trading: bool = True

    symbol: str = "BTCUSDT"
    kraken_symbol: str = "XBTUSDT"
    binance_depth_levels: int = 20
    sequence_window: int = 32
    dashboard_history: int = 300

    start_price: float = 67000.0
    starting_balance: float = 100000.0
    trade_notional_cap: float = 2500.0
    risk_per_trade: float = 0.005
    daily_loss_limit: float = 1500.0
    max_drawdown: float = 3500.0

    maker_fee_bps: float = 1.5
    taker_fee_bps: float = 4.0
    slippage_bps: float = 1.5
    signal_threshold: float = 0.18
    min_signal_confidence: float = 0.15
    min_arb_edge_bps: float = 3.5

    spoofing_wall_notional: float = 75000.0
    spoofing_disappear_seconds: float = 4.0

    market_poll_interval: float = 0.35
    kraken_poll_interval: float = 1.0
    trading_loop_interval: float = 0.5

    backend_cors_origins: str = "http://localhost:3000"
    model_checkpoint: str = ""
    auth_secret_key: str = "change-this-secret-in-production"
    auth_token_ttl_hours: int = 12
    admin_email: str = "admin@quant.local"
    admin_name: str = "Quant Admin"
    admin_password: str = "change-this-admin-password"

    binance_api_key: str = ""
    binance_api_secret: str = ""
    binance_testnet: bool = True
    kraken_api_key: str = ""
    kraken_api_secret: str = ""

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.backend_cors_origins.split(",") if origin.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
