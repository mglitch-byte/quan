import type { DashboardSnapshot } from "../types/dashboard";

interface ArbitragePanelProps {
  snapshot: DashboardSnapshot;
}

export function ArbitragePanel({ snapshot }: ArbitragePanelProps) {
  return (
    <section className="panel">
      <div className="panel-header">
        <div>
          <div className="eyebrow">Execution intelligence</div>
          <h3>Arbitrage and spoofing monitor</h3>
        </div>
      </div>

      <div className="arb-list">
        {snapshot.arbitrage.length === 0 ? (
          <div className="arb-card">
            <strong>No cross-exchange edge</strong>
            <p>Net opportunity is below the configured cost-adjusted threshold.</p>
          </div>
        ) : (
          snapshot.arbitrage.map((item) => (
            <div className="arb-card" key={`${item.buy_exchange}-${item.sell_exchange}`}>
              <strong>
                Buy {item.buy_exchange}, sell {item.sell_exchange}
              </strong>
              <p>
                Gross {item.gross_edge_bps.toFixed(2)} bps | net {item.net_edge_bps.toFixed(2)} bps
              </p>
            </div>
          ))
        )}
      </div>

      <div className="spoof-list">
        <div className="ladder-title">Recent spoofing alerts</div>
        {snapshot.spoofing_events.length === 0 ? (
          <div className="muted-copy">No disappearing liquidity walls flagged in the latest window.</div>
        ) : (
          snapshot.spoofing_events.map((event) => (
            <div className="spoof-row" key={`${event.timestamp}-${event.price}`}>
              <span>{event.side}</span>
              <span>{event.price.toFixed(2)}</span>
              <span>{event.quantity.toFixed(4)}</span>
              <strong>{event.severity.toFixed(2)}</strong>
            </div>
          ))
        )}
      </div>
    </section>
  );
}

