import type { DashboardSnapshot, EquityPoint, TradeRecord } from "./dashboard";

export interface BacktestMetrics {
  net_pnl: number;
  sharpe_ratio: number;
  max_drawdown: number;
  win_rate: number;
  trades: number;
  average_trade_pnl: number;
}

export interface BacktestResponse {
  metrics: BacktestMetrics;
  equity_curve: EquityPoint[];
  trades: TradeRecord[];
  parameters: Record<string, unknown>;
}

export type { DashboardSnapshot };

