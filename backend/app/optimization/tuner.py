from __future__ import annotations

from itertools import islice, product

from app.schemas.backtest import BacktestRequest, OptimizationRequest, OptimizationResponse, OptimizationTrial
from app.simulation.backtester import OrderBookBacktester


class SharpeOptimizer:
    def __init__(self, backtester: OrderBookBacktester) -> None:
        self.backtester = backtester

    async def run(self, request: OptimizationRequest) -> OptimizationResponse:
        parameter_names = list(request.parameter_grid.keys())
        combinations = product(*(request.parameter_grid[name] for name in parameter_names))

        leaderboard: list[OptimizationTrial] = []
        best_trial: OptimizationTrial | None = None
        best_backtest = None

        for values in islice(combinations, request.max_trials):
            parameters = dict(zip(parameter_names, values))
            backtest_request = request.base_request.model_copy(update=parameters)
            backtest = await self.backtester.run(BacktestRequest(**backtest_request.model_dump()))
            trial = OptimizationTrial(
                parameters={name: float(value) for name, value in parameters.items()},
                sharpe_ratio=backtest.metrics.sharpe_ratio,
                net_pnl=backtest.metrics.net_pnl,
                max_drawdown=backtest.metrics.max_drawdown,
            )
            leaderboard.append(trial)

            if best_trial is None or trial.sharpe_ratio > best_trial.sharpe_ratio:
                best_trial = trial
                best_backtest = backtest

        leaderboard.sort(key=lambda item: item.sharpe_ratio, reverse=True)
        assert best_trial is not None and best_backtest is not None
        return OptimizationResponse(
            best_parameters=best_trial.parameters,
            best_backtest=best_backtest,
            leaderboard=leaderboard,
        )

