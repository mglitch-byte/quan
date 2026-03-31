import type { TradeRecord } from "../types/dashboard";

interface TradeTableProps {
  trades: TradeRecord[];
}

export function TradeTable({ trades }: TradeTableProps) {
  return (
    <section className="panel">
      <div className="panel-header">
        <div>
          <div className="eyebrow">Trade history</div>
          <h3>Recent executions</h3>
        </div>
      </div>
      <div className="table-shell">
        <table>
          <thead>
            <tr>
              <th>Time</th>
              <th>Side</th>
              <th>Qty</th>
              <th>Fill</th>
              <th>PnL</th>
              <th>Venue</th>
            </tr>
          </thead>
          <tbody>
            {trades.length === 0 ? (
              <tr>
                <td colSpan={6} className="table-empty">
                  No trades yet. The runtime is waiting for a high-conviction setup.
                </td>
              </tr>
            ) : (
              trades.map((trade) => (
                <tr key={trade.trade_id}>
                  <td>{new Date(trade.timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" })}</td>
                  <td className={`table-side table-side-${trade.side}`}>{trade.side}</td>
                  <td>{trade.quantity.toFixed(4)}</td>
                  <td>{trade.fill_price.toFixed(2)}</td>
                  <td>{trade.realized_pnl.toFixed(2)}</td>
                  <td>{trade.venue}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}

