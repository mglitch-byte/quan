# Quant Microstructure AI Trading Stack

Production-oriented scaffold for an AI-assisted crypto trading platform with:

- FastAPI backend with modular services
- PyTorch hybrid LSTM + Transformer sequence model
- Q-learning style reinforcement learning agent
- Binance order book ingestion with synthetic/demo fallback
- Spoofing detection and execution intelligence filters
- Cross-exchange arbitrage monitoring for Binance and Kraken
- Prop-style risk limits, kill switch, and paper/live execution routing
- Order book backtesting, Sharpe optimization, and training utilities
- React operations dashboard for live PnL, equity, and trade history
- Dockerized runtime via `docker-compose up`

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/mglitch-byte/quan)

## Quick Start

1. Copy `.env.example` to `.env`.
2. Keep `DEMO_MODE=true` and `PAPER_TRADING=true` for safe local runs.
3. Start the stack:

```bash
docker-compose up --build
```

## Endpoints

- Backend API: `http://localhost:8000`
- Backend docs: `http://localhost:8000/docs`
- Prometheus metrics: `http://localhost:8000/metrics`
- Dashboard: `http://localhost:3000`

## Render Deploy

Use the Deploy to Render button above or open:

`https://render.com/deploy?repo=https://github.com/mglitch-byte/quan`

Render will create:

- `quant-microstructure-api` as a private backend service
- `quant-microstructure-ui` as the public dashboard

During setup, enter a strong value for `ADMIN_PASSWORD` when Render prompts for it.

## Live Trading Safety

The stack defaults to paper trading and synthetic/demo feeds. To enable live routing:

- Set `DEMO_MODE=false`
- Set `PAPER_TRADING=false`
- Provide Binance API credentials in `.env`
- Review limits like `DAILY_LOSS_LIMIT`, `MAX_DRAWDOWN`, and `TRADE_NOTIONAL_CAP`

## Notes

- The default runtime is intentionally safe and demo-friendly.
- Real exchange connectivity is implemented, but paper/demo mode remains the default execution path.
- For production deployment, add secrets management, CI/CD, persistent storage, auth, and external observability backends.
