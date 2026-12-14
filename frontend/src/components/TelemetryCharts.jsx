import React from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { TrendingUp } from "lucide-react";

function ChartPanel({ title, subtitle, children }) {
  return (
    <div className="rounded-xl bg-obsidian-950/80 border border-slate-800 p-4">
      <div className="flex items-baseline justify-between mb-3">
        <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-200">
          {title}
        </h3>
        <span className="text-[11px] font-mono text-slate-400">{subtitle}</span>
      </div>
      <div className="h-56 w-full">{children}</div>
    </div>
  );
}

const TOOLTIP_STYLE = {
  backgroundColor: "#0a0f1d",
  borderColor: "#1e293b",
  borderRadius: "8px",
  fontSize: "12px",
  color: "#e2e8f0",
};

export default function TelemetryCharts({ history }) {
  const chartData = (history || []).map((item, idx) => ({
    idx: idx + 1,
    time: item.recorded_at
      ? new Date(item.recorded_at).toLocaleTimeString([], {
          minute: "2-digit",
          second: "2-digit",
        })
      : `#${item.id}`,
    speed_kmh: item.speed_kmh,
    rpm: item.rpm,
    fuel_litres: item.fuel_litres,
    fl: item.front_left_tyre_temp,
    fr: item.front_right_tyre_temp,
    rl: item.rear_left_tyre_temp,
    rr: item.rear_right_tyre_temp,
  }));

  return (
    <section className="panel-surface rounded-xl p-5 border border-slate-800/80">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <TrendingUp className="h-4 w-4 text-cyan-400" />
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-200">
            Telemetry Traces
          </h2>
        </div>
        <span className="text-[11px] font-mono text-slate-400">
          Showing {chartData.length} recent sample{chartData.length === 1 ? "" : "s"}
        </span>
      </div>

      {chartData.length === 0 ? (
        <div
          className="rounded-lg border border-dashed border-slate-700/80 bg-obsidian-950/50 p-10 text-center"
          data-testid="charts-empty-state"
        >
          <p className="text-sm font-medium text-slate-300">
            No Telemetry History for Charts
          </p>
          <p className="text-xs text-slate-400 mt-1">
            Speed, RPM, tyre temperature, and fuel traces appear automatically once telemetry arrives.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <ChartPanel title="Speed History" subtitle="km/h">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={chartData}>
                <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" />
                <XAxis dataKey="time" stroke="#64748b" tick={{ fontSize: 10 }} />
                <YAxis stroke="#64748b" tick={{ fontSize: 10 }} domain={[0, "auto"]} />
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Line
                  type="monotone"
                  dataKey="speed_kmh"
                  name="Speed (km/h)"
                  stroke="#22d3ee"
                  strokeWidth={2}
                  dot={false}
                  isAnimationActive={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </ChartPanel>

          <ChartPanel title="Engine RPM History" subtitle="RPM">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={chartData}>
                <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" />
                <XAxis dataKey="time" stroke="#64748b" tick={{ fontSize: 10 }} />
                <YAxis stroke="#64748b" tick={{ fontSize: 10 }} domain={[0, 9000]} />
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Line
                  type="monotone"
                  dataKey="rpm"
                  name="RPM"
                  stroke="#3b82f6"
                  strokeWidth={2}
                  dot={false}
                  isAnimationActive={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </ChartPanel>

          <ChartPanel title="Tyre Temperature Comparison" subtitle="°C (FL / FR / RL / RR)">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={chartData}>
                <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" />
                <XAxis dataKey="time" stroke="#64748b" tick={{ fontSize: 10 }} />
                <YAxis stroke="#64748b" tick={{ fontSize: 10 }} domain={["auto", "auto"]} />
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Legend wrapperStyle={{ fontSize: "11px" }} />
                <Line type="monotone" dataKey="fl" name="FL" stroke="#22d3ee" strokeWidth={1.75} dot={false} isAnimationActive={false} />
                <Line type="monotone" dataKey="fr" name="FR" stroke="#f97316" strokeWidth={1.75} dot={false} isAnimationActive={false} />
                <Line type="monotone" dataKey="rl" name="RL" stroke="#3b82f6" strokeWidth={1.75} dot={false} isAnimationActive={false} />
                <Line type="monotone" dataKey="rr" name="RR" stroke="#38bdf8" strokeWidth={1.75} dot={false} isAnimationActive={false} />
              </LineChart>
            </ResponsiveContainer>
          </ChartPanel>

          <ChartPanel title="Fuel Level Over Time" subtitle="Litres">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={chartData}>
                <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" />
                <XAxis dataKey="time" stroke="#64748b" tick={{ fontSize: 10 }} />
                <YAxis stroke="#64748b" tick={{ fontSize: 10 }} domain={[0, 120]} />
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Line
                  type="monotone"
                  dataKey="fuel_litres"
                  name="Fuel (L)"
                  stroke="#10b981"
                  strokeWidth={2}
                  dot={false}
                  isAnimationActive={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </ChartPanel>
        </div>
      )}
    </section>
  );
}
