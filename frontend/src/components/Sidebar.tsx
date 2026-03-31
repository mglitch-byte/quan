import type { DashboardSnapshot } from "../types/dashboard";

interface SidebarProps {
  snapshot: DashboardSnapshot;
  streamStatus: string;
  backtestMessage: string;
  userEmail: string;
  onControl: (action: "start" | "stop" | "kill-switch" | "reset-kill-switch") => Promise<void>;
  onBacktest: () => Promise<void>;
  onLogout: () => void;
}

export function Sidebar({
  snapshot,
  streamStatus,
  backtestMessage,
  userEmail,
  onControl,
  onBacktest,
  onLogout,
}: SidebarProps) {
  return (
    <aside className="sidebar">
      <div>
        <div className="eyebrow">Execution cockpit</div>
        <h1 className="brand-mark">Quant Microstructure AI</h1>
        <p className="sidebar-copy">
          Live order-flow intelligence, cross-exchange monitoring, and risk-aware execution controls.
        </p>
      </div>

      <div className="sidebar-stack">
        <div className="status-row">
          <span>Environment</span>
          <strong>{snapshot.environment}</strong>
        </div>
        <div className="status-row">
          <span>Runtime</span>
          <strong>{snapshot.status}</strong>
        </div>
        <div className="status-row">
          <span>Feed</span>
          <strong>{streamStatus}</strong>
        </div>
        <div className="status-row">
          <span>Symbol</span>
          <strong>{snapshot.symbol}</strong>
        </div>
        <div className="status-row">
          <span>Admin</span>
          <strong>{userEmail}</strong>
        </div>
      </div>

      <div className="control-block">
        <button className="control-button control-button-primary" onClick={() => void onControl("start")}>
          Start runtime
        </button>
        <button className="control-button" onClick={() => void onControl("stop")}>
          Stop runtime
        </button>
        <button className="control-button" onClick={() => void onControl("kill-switch")}>
          Engage kill switch
        </button>
        <button className="control-button" onClick={() => void onControl("reset-kill-switch")}>
          Reset kill switch
        </button>
        <button className="control-button" onClick={() => void onBacktest()}>
          Run synthetic backtest
        </button>
        <button className="control-button" onClick={onLogout}>
          Log out
        </button>
      </div>

      <div className="sidebar-footer">
        <div className="footer-label">Backtest status</div>
        <div className="footer-copy">{backtestMessage || "No ad-hoc backtest submitted in this session."}</div>
      </div>
    </aside>
  );
}

