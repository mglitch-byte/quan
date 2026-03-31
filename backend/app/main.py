from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import make_asgi_app

from app.api.routes_backtest import router as backtest_router
from app.api.routes_auth import router as auth_router
from app.api.routes_control import router as control_router
from app.api.routes_dashboard import router as dashboard_router
from app.api.routes_health import router as health_router
from app.api.routes_optimization import router as optimization_router
from app.auth.service import AuthService
from app.core.config import get_settings
from app.core.container import AppContainer
from app.core.logging import configure_logging
from app.services.dashboard_stream import DashboardHub
from app.services.market_state import MarketStateStore
from app.services.monitoring import MonitoringService
from app.services.runtime import TradingRuntime
from app.optimization.tuner import SharpeOptimizer
from app.simulation.backtester import OrderBookBacktester


settings = get_settings()
configure_logging(settings.app_env)

state_store = MarketStateStore(settings)
dashboard_hub = DashboardHub()
monitoring = MonitoringService()
auth_service = AuthService(settings)
runtime = TradingRuntime(settings, state_store, dashboard_hub, monitoring)
backtester = OrderBookBacktester(settings)
optimizer = SharpeOptimizer(backtester)
container = AppContainer(
    settings=settings,
    auth_service=auth_service,
    state_store=state_store,
    dashboard_hub=dashboard_hub,
    monitoring=monitoring,
    runtime=runtime,
    backtester=backtester,
    optimizer=optimizer,
)

app = FastAPI(title=settings.app_name, version="1.0.0", docs_url="/docs", redoc_url="/redoc")
app.state.container = container

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(auth_router)
app.include_router(dashboard_router)
app.include_router(backtest_router)
app.include_router(optimization_router)
app.include_router(control_router)
app.mount("/metrics", make_asgi_app())


@app.on_event("startup")
async def startup() -> None:
    auth_service.initialize()
    await runtime.open()
    if settings.auto_start:
        await runtime.start()
    else:
        await state_store.set_status("stopped")


@app.on_event("shutdown")
async def shutdown() -> None:
    await runtime.shutdown()


@app.get("/")
async def root() -> dict[str, str]:
    return {
        "name": settings.app_name,
        "docs": "/docs",
        "dashboard_api": "/api/dashboard/overview",
        "metrics": "/metrics",
    }
