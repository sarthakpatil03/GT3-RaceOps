import React from "react";
import { BarChart3 } from "lucide-react";

function toFiniteNumber(value) {
  if (value === null || value === undefined || typeof value === "boolean") {
    return null;
  }
  const num = Number(value);
  return Number.isFinite(num) ? num : null;
}

function formatMetric(value, decimals = 2) {
  const num = toFiniteNumber(value);
  return num === null ? "—" : num.toFixed(decimals);
}

function StatCard({ label, value, unit, accent = "text-white" }) {
  return (
    <div className="rounded-lg bg-obsidian-950/80 border border-slate-800 p-3.5">
      <div className="text-[11px] uppercase tracking-wider text-slate-400">
        {label}
      </div>
      <div className="mt-1 flex items-baseline gap-1.5">
        <span className={`text-xl font-mono font-bold tabular-nums ${accent}`}>
          {value}
        </span>
        {unit && <span className="text-xs text-slate-400">{unit}</span>}
      </div>
    </div>
  );
}

export default function AnalyticsPanel({ analyticsData }) {
  const analytics = analyticsData?.analytics || null;

  return (
    <section className="panel-surface rounded-xl p-5 border border-slate-800/80">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <BarChart3 className="h-4 w-4 text-cyan-400" />
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-200">
            Session Analytics
          </h2>
        </div>
        {analyticsData?.race_id && (
          <span className="text-[11px] font-mono text-slate-400">
            Race #{analyticsData.race_id} • {analytics?.sample_count ?? 0} samples
          </span>
        )}
      </div>

      {!analytics || analytics.sample_count === 0 ? (
        <div
          className="rounded-lg border border-dashed border-slate-700/80 bg-obsidian-950/50 p-6 text-center text-xs text-slate-400"
          data-testid="analytics-empty-state"
        >
          Analytics summary will populate once telemetry samples are recorded.
        </div>
      ) : (
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
          <StatCard
            label="Average Speed"
            value={formatMetric(analytics.average_speed_kmh, 2)}
            unit="km/h"
            accent="text-cyan-300"
          />
          <StatCard
            label="Maximum Speed"
            value={formatMetric(analytics.max_speed_kmh, 2)}
            unit="km/h"
            accent="text-blue-300"
          />
          <StatCard
            label="Average RPM"
            value={formatMetric(analytics.average_rpm, 0)}
            unit="rpm"
          />
          <StatCard
            label="Fuel Consumed"
            value={formatMetric(analytics.fuel_consumption?.total_fuel_consumed_litres, 2)}
            unit="L"
            accent="text-emerald-300"
          />
          <StatCard
            label="Avg Tyre Temp"
            value={formatMetric(analytics.average_tyre_temperature_c?.overall, 2)}
            unit="°C"
            accent={
              toFiniteNumber(analytics.average_tyre_temperature_c?.overall) !== null &&
              toFiniteNumber(analytics.average_tyre_temperature_c?.overall) >= 105
                ? "text-orange-400"
                : "text-cyan-200"
            }
          />
        </div>
      )}
    </section>
  );
}
