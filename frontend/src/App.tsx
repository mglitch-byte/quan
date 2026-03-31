import { motion } from "framer-motion";
import { useCallback, useState } from "react";

import { clearStoredSession, controlRuntime, getStoredSession, login, persistSession, runBacktest } from "./api/client";
import { ArbitragePanel } from "./components/ArbitragePanel";
import { EquityChart } from "./components/EquityChart";
import { LoginScreen } from "./components/LoginScreen";
import { OrderFlowPanel } from "./components/OrderFlowPanel";
import { RiskStrip } from "./components/RiskStrip";
import { Sidebar } from "./components/Sidebar";
import { SignalHeader } from "./components/SignalHeader";
import { TradeTable } from "./components/TradeTable";
import { useDashboardStream } from "./hooks/useDashboardStream";
import type { AuthSession } from "./types/auth";

export default function App() {
  const [session, setSession] = useState<AuthSession | null>(() => getStoredSession());
  const handleUnauthorized = useCallback(() => {
    clearStoredSession();
    setSession(null);
  }, []);
  const { data, loading, streamStatus, setData } = useDashboardStream(session?.token ?? null, handleUnauthorized);
  const [backtestMessage, setBacktestMessage] = useState<string>("");

  const handleControl = async (action: "start" | "stop" | "kill-switch" | "reset-kill-switch") => {
    if (!session) return;
    const snapshot = await controlRuntime(action, session.token);
    setData(snapshot);
  };

  const handleBacktest = async () => {
    if (!session) return;
    const response = await runBacktest(session.token);
    setBacktestMessage(
      `Backtest Sharpe ${response.metrics.sharpe_ratio.toFixed(2)} | net PnL ${response.metrics.net_pnl.toFixed(2)}`,
    );
  };

  const handleLogin = async (email: string, password: string) => {
    const response = await login(email, password);
    const nextSession: AuthSession = {
      token: response.access_token,
      user: response.user,
      expiresAt: response.expires_at,
    };
    persistSession(nextSession);
    setSession(nextSession);
  };

  if (!session) {
    return <LoginScreen onLogin={handleLogin} />;
  }

  if (loading || !data) {
    return (
      <main className="loading-shell">
        <div className="loading-mark">Quant Microstructure AI</div>
        <div className="loading-copy">Hydrating market state and execution telemetry...</div>
      </main>
    );
  }

  return (
    <div className="app-shell">
      <Sidebar
        snapshot={data}
        streamStatus={streamStatus}
        backtestMessage={backtestMessage}
        userEmail={session.user.email}
        onControl={handleControl}
        onBacktest={handleBacktest}
        onLogout={handleUnauthorized}
      />

      <main className="workspace">
        <motion.section
          className="workspace-section"
          initial={{ opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.45 }}
        >
          <SignalHeader snapshot={data} streamStatus={streamStatus} />
        </motion.section>

        <motion.section
          className="workspace-grid workspace-grid-primary"
          initial={{ opacity: 0, y: 22 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.08 }}
        >
          <EquityChart snapshot={data} />
          <OrderFlowPanel snapshot={data} />
        </motion.section>

        <motion.section
          className="workspace-section"
          initial={{ opacity: 0, y: 24 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.55, delay: 0.12 }}
        >
          <RiskStrip snapshot={data} />
        </motion.section>

        <motion.section
          className="workspace-grid workspace-grid-secondary"
          initial={{ opacity: 0, y: 24 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.18 }}
        >
          <TradeTable trades={data.trades} />
          <ArbitragePanel snapshot={data} />
        </motion.section>
      </main>
    </div>
  );
}
