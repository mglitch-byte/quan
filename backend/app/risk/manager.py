from __future__ import annotations

from datetime import date

from app.core.config import Settings
from app.schemas.trading import PortfolioSnapshot, RiskSnapshot


class RiskManager:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.kill_switch = False
        self.rejection_reason: str | None = None
        self.peak_equity = settings.starting_balance
        self.day_anchor = date.today()
        self.day_start_equity = settings.starting_balance

    def update(self, portfolio: PortfolioSnapshot) -> RiskSnapshot:
        today = portfolio.timestamp.date()
        if today != self.day_anchor:
            self.day_anchor = today
            self.day_start_equity = portfolio.equity

        self.peak_equity = max(self.peak_equity, portfolio.equity)

        current_daily_loss = max(self.day_start_equity - portfolio.equity, 0.0)
        current_drawdown = max(self.peak_equity - portfolio.equity, 0.0)

        if current_daily_loss >= self.settings.daily_loss_limit:
            self.engage_kill_switch("Daily loss limit breached")
        elif current_drawdown >= self.settings.max_drawdown:
            self.engage_kill_switch("Max drawdown breached")

        return RiskSnapshot(
            daily_loss_limit=self.settings.daily_loss_limit,
            max_drawdown=self.settings.max_drawdown,
            current_daily_loss=current_daily_loss,
            current_drawdown=current_drawdown,
            risk_on=not self.kill_switch,
            kill_switch=self.kill_switch,
            rejection_reason=self.rejection_reason,
        )

    def position_size(self, equity: float, price: float, volatility: float) -> float:
        if self.kill_switch or equity <= 0 or price <= 0:
            return 0.0

        risk_budget = equity * self.settings.risk_per_trade
        unit_risk = max(price * max(volatility, 0.0005), price * 0.001)
        size_from_risk = risk_budget / unit_risk
        size_from_cap = self.settings.trade_notional_cap / price
        return round(max(min(size_from_risk, size_from_cap), 0.0), 6)

    def allow_trade(self, portfolio: PortfolioSnapshot, notional: float) -> tuple[bool, str | None]:
        risk_snapshot = self.update(portfolio)
        if risk_snapshot.kill_switch:
            return False, risk_snapshot.rejection_reason
        if notional > self.settings.trade_notional_cap:
            self.rejection_reason = "Trade notional exceeds cap"
            return False, self.rejection_reason
        self.rejection_reason = None
        return True, None

    def engage_kill_switch(self, reason: str) -> None:
        self.kill_switch = True
        self.rejection_reason = reason

    def reset_kill_switch(self, equity: float) -> None:
        self.kill_switch = False
        self.rejection_reason = None
        self.day_start_equity = equity
        self.peak_equity = max(self.peak_equity, equity)
