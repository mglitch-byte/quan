export type SignalKind = "buy" | "sell" | "hold";

export interface OrderBookLevel {
  price: number;
  quantity: number;
}

export interface OrderBookDigest {
  exchange: string;
  symbol: string;
  best_bid: number;
  best_ask: number;
  mid_price: number;
  spread_bps: number;
  bids: OrderBookLevel[];
  asks: OrderBookLevel[];
}

export interface OrderFlowFeatures {
  obi: number;
  spread_bps: number;
  mean_flow: number;
  trend_flow: number;
  volatility: number;
  momentum: number;
  bid_wall_ratio: number;
  ask_wall_ratio: number;
  depth_pressure: number;
  spoofing_score: number;
}

export interface SignalDecision {
  signal: SignalKind;
  confidence: number;
  model_score: number;
  heuristic_score: number;
  combined_score: number;
  rl_action: SignalKind;
  expected_edge_bps: number;
  execution_allowed: boolean;
  execution_trust: number;
  blocked_reason?: string | null;
  rationale: string[];
}

export interface PositionState {
  side: "long" | "short" | "flat";
  quantity: number;
  avg_entry_price: number;
  mark_price: number;
  unrealized_pnl: number;
}

export interface PortfolioSnapshot {
  starting_balance: number;
  equity: number;
  realized_pnl: number;
  unrealized_pnl: number;
  fees_paid: number;
  daily_pnl: number;
  position: PositionState;
}

export interface RiskSnapshot {
  daily_loss_limit: number;
  max_drawdown: number;
  current_daily_loss: number;
  current_drawdown: number;
  risk_on: boolean;
  kill_switch: boolean;
  rejection_reason?: string | null;
}

export interface TradeRecord {
  trade_id: string;
  timestamp: string;
  venue: string;
  symbol: string;
  side: "buy" | "sell";
  quantity: number;
  fill_price: number;
  notional: number;
  fees: number;
  slippage_bps: number;
  signal: SignalKind;
  confidence: number;
  realized_pnl: number;
  reason: string;
}

export interface EquityPoint {
  timestamp: string;
  equity: number;
  pnl: number;
}

export interface ArbitrageOpportunity {
  symbol: string;
  buy_exchange: string;
  sell_exchange: string;
  gross_edge_bps: number;
  net_edge_bps: number;
  spread_value: number;
  actionable: boolean;
}

export interface SpoofingEvent {
  timestamp: string;
  side: "bid" | "ask";
  price: number;
  quantity: number;
  severity: number;
  note: string;
}

export interface DashboardSnapshot {
  status: "starting" | "running" | "stopped" | "degraded";
  environment: string;
  symbol: string;
  last_update: string;
  portfolio: PortfolioSnapshot;
  risk: RiskSnapshot;
  current_signal: SignalDecision;
  orderflow: OrderFlowFeatures;
  orderbook: OrderBookDigest;
  trades: TradeRecord[];
  equity_curve: EquityPoint[];
  arbitrage: ArbitrageOpportunity[];
  spoofing_events: SpoofingEvent[];
  feature_importance: Record<string, number>;
}

