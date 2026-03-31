import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { DashboardSnapshot } from "../types/dashboard";

interface EquityChartProps {
  snapshot: DashboardSnapshot;
}

export function EquityChart({ snapshot }: EquityChartProps) {
  const chartData = snapshot.equity_curve.map((point) => ({
    time: new Date(point.timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
    equity: Number(point.equity.toFixed(2)),
    pnl: Number(point.pnl.toFixed(2)),
  }));

  return (
    <section className="panel">
      <div className="panel-header">
        <div>
          <div className="eyebrow">Equity curve</div>
          <h3>Intraday capital trajectory</h3>
        </div>
      </div>
      <div className="chart-shell">
        <ResponsiveContainer width="100%" height={320}>
          <AreaChart data={chartData}>
            <defs>
              <linearGradient id="equityFill" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#d39d57" stopOpacity={0.55} />
                <stop offset="100%" stopColor="#d39d57" stopOpacity={0.05} />
              </linearGradient>
            </defs>
            <CartesianGrid stroke="rgba(255,255,255,0.07)" vertical={false} />
            <XAxis dataKey="time" stroke="rgba(255,255,255,0.55)" tickLine={false} axisLine={false} />
            <YAxis
              stroke="rgba(255,255,255,0.55)"
              tickLine={false}
              axisLine={false}
              domain={["dataMin - 50", "dataMax + 50"]}
            />
            <Tooltip
              contentStyle={{
                background: "#11161c",
                border: "1px solid rgba(255,255,255,0.1)",
                borderRadius: 16,
                color: "#f0e8dd",
              }}
            />
            <Area type="monotone" dataKey="equity" stroke="#d39d57" strokeWidth={2.4} fill="url(#equityFill)" />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}

