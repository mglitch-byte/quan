import type { DashboardSnapshot } from "../types/dashboard";

interface RiskStripProps {
  snapshot: DashboardSnapshot;
}

function ratio(current: number, limit: number) {
  if (!limit) return 0;
  return Math.min((current / limit) * 100, 100);
}

export function RiskStrip({ snapshot }: RiskStripProps) {
  return (
    <section className="risk-strip">
      <div className="risk-panel">
        <span className="metric-label">Daily loss budget used</span>
        <strong>
          {snapshot.risk.current_daily_loss.toFixed(2)} / {snapshot.risk.daily_loss_limit.toFixed(2)}
        </strong>
        <div className="progress-track">
          <div className="progress-fill" style={{ width: `${ratio(snapshot.risk.current_daily_loss, snapshot.risk.daily_loss_limit)}%` }} />
        </div>
      </div>
      <div className="risk-panel">
        <span className="metric-label">Drawdown budget used</span>
        <strong>
          {snapshot.risk.current_drawdown.toFixed(2)} / {snapshot.risk.max_drawdown.toFixed(2)}
        </strong>
        <div className="progress-track">
          <div className="progress-fill progress-fill-warning" style={{ width: `${ratio(snapshot.risk.current_drawdown, snapshot.risk.max_drawdown)}%` }} />
        </div>
      </div>
      <div className="risk-panel">
        <span className="metric-label">Kill switch</span>
        <strong>{snapshot.risk.kill_switch ? "Engaged" : "Idle"}</strong>
        <p className="muted-copy">{snapshot.risk.rejection_reason ?? "Risk engine is allowing new orders."}</p>
      </div>
    </section>
  );
}

