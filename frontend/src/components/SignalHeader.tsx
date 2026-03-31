import type { DashboardSnapshot } from "../types/dashboard";

interface SignalHeaderProps {
  snapshot: DashboardSnapshot;
  streamStatus: string;
}

function formatCurrency(value: number) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 2,
  }).format(value);
}

export function SignalHeader({ snapshot, streamStatus }: SignalHeaderProps) {
  const signal = snapshot.current_signal.signal;
  return (
    <section className="hero-panel">
      <div className="hero-copy">
        <div className="eyebrow">Live signal state</div>
        <div className="signal-row">
          <span className="signal-chip" data-signal={signal}>
            {signal}
          </span>
          <span className="signal-meta">confidence {snapshot.current_signal.confidence.toFixed(2)}</span>
          <span className="signal-meta">trust {snapshot.current_signal.execution_trust.toFixed(2)}</span>
          <span className="signal-meta">{streamStatus}</span>
        </div>
        <h2 className="hero-title">{snapshot.symbol} execution state</h2>
        <p className="hero-body">
          {snapshot.current_signal.rationale.join(" • ")}
          {snapshot.current_signal.blocked_reason ? ` | blocked: ${snapshot.current_signal.blocked_reason}` : ""}
        </p>
      </div>

      <div className="hero-metrics">
        <div>
          <span className="metric-label">Equity</span>
          <strong>{formatCurrency(snapshot.portfolio.equity)}</strong>
        </div>
        <div>
          <span className="metric-label">Daily PnL</span>
          <strong>{formatCurrency(snapshot.portfolio.daily_pnl)}</strong>
        </div>
        <div>
          <span className="metric-label">Expected edge</span>
          <strong>{snapshot.current_signal.expected_edge_bps.toFixed(2)} bps</strong>
        </div>
        <div>
          <span className="metric-label">Position</span>
          <strong>
            {snapshot.portfolio.position.side} {snapshot.portfolio.position.quantity.toFixed(4)}
          </strong>
        </div>
      </div>
    </section>
  );
}

