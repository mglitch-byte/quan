import type { DashboardSnapshot } from "../types/dashboard";

interface OrderFlowPanelProps {
  snapshot: DashboardSnapshot;
}

function metricLabel(value: number) {
  return value >= 0 ? `+${value.toFixed(3)}` : value.toFixed(3);
}

export function OrderFlowPanel({ snapshot }: OrderFlowPanelProps) {
  const bidBase = Math.max(...snapshot.orderbook.bids.map((level) => level.quantity), 1);
  const askBase = Math.max(...snapshot.orderbook.asks.map((level) => level.quantity), 1);

  return (
    <section className="panel panel-flow">
      <div className="panel-header">
        <div>
          <div className="eyebrow">Order flow</div>
          <h3>Microstructure pressure</h3>
        </div>
      </div>

      <div className="metric-grid">
        <div className="metric-cell">
          <span>OBI</span>
          <strong>{metricLabel(snapshot.orderflow.obi)}</strong>
        </div>
        <div className="metric-cell">
          <span>Spread</span>
          <strong>{snapshot.orderflow.spread_bps.toFixed(2)} bps</strong>
        </div>
        <div className="metric-cell">
          <span>Trend</span>
          <strong>{metricLabel(snapshot.orderflow.trend_flow)}</strong>
        </div>
        <div className="metric-cell">
          <span>Momentum</span>
          <strong>{metricLabel(snapshot.orderflow.momentum)}</strong>
        </div>
        <div className="metric-cell">
          <span>Volatility</span>
          <strong>{snapshot.orderflow.volatility.toFixed(4)}</strong>
        </div>
        <div className="metric-cell">
          <span>Spoofing</span>
          <strong>{snapshot.orderflow.spoofing_score.toFixed(2)}</strong>
        </div>
      </div>

      <div className="ladder">
        <div className="ladder-column">
          <div className="ladder-title">Bid depth</div>
          {snapshot.orderbook.bids.map((level) => (
            <div className="ladder-row" key={`bid-${level.price}`}>
              <span>{level.price.toFixed(2)}</span>
              <div className="depth-bar">
                <div className="depth-fill depth-fill-bid" style={{ width: `${(level.quantity / bidBase) * 100}%` }} />
              </div>
              <strong>{level.quantity.toFixed(4)}</strong>
            </div>
          ))}
        </div>

        <div className="ladder-column">
          <div className="ladder-title">Ask depth</div>
          {snapshot.orderbook.asks.map((level) => (
            <div className="ladder-row" key={`ask-${level.price}`}>
              <span>{level.price.toFixed(2)}</span>
              <div className="depth-bar">
                <div className="depth-fill depth-fill-ask" style={{ width: `${(level.quantity / askBase) * 100}%` }} />
              </div>
              <strong>{level.quantity.toFixed(4)}</strong>
            </div>
          ))}
        </div>
      </div>

      <div className="importance-block">
        <div className="ladder-title">Feature importance</div>
        {Object.entries(snapshot.feature_importance).length === 0 ? (
          <div className="muted-copy">Model context is still warming up.</div>
        ) : (
          Object.entries(snapshot.feature_importance)
            .sort((a, b) => b[1] - a[1])
            .slice(0, 5)
            .map(([name, value]) => (
              <div className="importance-row" key={name}>
                <span>{name}</span>
                <div className="importance-track">
                  <div className="importance-fill" style={{ width: `${value * 100}%` }} />
                </div>
                <strong>{(value * 100).toFixed(1)}%</strong>
              </div>
            ))
        )}
      </div>
    </section>
  );
}

