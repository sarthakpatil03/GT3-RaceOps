import React from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Compass,
  Flame,
  Fuel,
  History,
  Info,
  ShieldAlert,
  Thermometer,
  Wrench,
} from "lucide-react";

function decisionStyles(decision) {
  switch (decision) {
    case "PIT RECOMMENDED":
      return {
        badge: "bg-red-500/20 border-red-400/60 text-red-200",
        card: "border-red-500/40",
      };
    case "CONSIDER PIT STOP":
      return {
        badge: "bg-orange-500/20 border-orange-400/60 text-orange-200",
        card: "border-orange-500/40",
      };
    case "MONITOR":
      return {
        badge: "bg-blue-500/20 border-blue-400/50 text-blue-200",
        card: "border-blue-500/35",
      };
    default:
      return {
        badge: "bg-emerald-500/15 border-emerald-400/40 text-emerald-200",
        card: "border-slate-800/80",
      };
  }
}

function conditionColor(status) {
  switch (status) {
    case "CRITICAL":
      return "text-red-300";
    case "WARNING":
      return "text-orange-300";
    case "ELEVATED":
      return "text-blue-300";
    case "NORMAL":
      return "text-emerald-300";
    default:
      return "text-slate-400";
  }
}

export default function RaceStrategyPage({
  strategyData,
  loading,
  error,
  targetLapsInput,
  onChangeTargetLaps,
}) {
  const raceCondition = strategyData?.race_condition || "NO_RACE";
  const freshness = strategyData?.telemetry_freshness || {};
  const progress = strategyData?.progress || {};
  const rec = strategyData?.recommendation || {};
  const fuel = strategyData?.fuel_strategy || {};
  const tyre = strategyData?.tyre_strategy || {};
  const brake = strategyData?.brake_strategy || {};
  const history = strategyData?.history || [];

  const decision = rec.decision || "STAY OUT";
  const styles = decisionStyles(decision);
  const observed = rec.observed_values || null;

  return (
    <div className="space-y-5" data-testid="race-strategy-page">
      {/* Header & Advisory Safety Notice */}
      <section className="panel-surface rounded-xl p-5 border border-slate-800/80">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-cyan-500/15 border border-cyan-400/30 text-cyan-300">
              <Compass className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-base font-bold uppercase tracking-wider text-white">
                Pit Strategy &amp; Pit Wall Decision Support
              </h2>
              <p className="text-xs text-slate-400 mt-0.5">
                Deterministic pit-wall guidance derived from live APEX-01 telemetry and completed laps
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <div className="flex items-center gap-2">
              <label
                htmlFor="strategy-target-laps"
                className="text-[11px] uppercase tracking-wider text-slate-400"
              >
                Planned Race Laps
              </label>
              <input
                id="strategy-target-laps"
                type="number"
                min={1}
                max={200}
                placeholder="Auto / Optional"
                value={targetLapsInput}
                onChange={(e) => onChangeTargetLaps(e.target.value)}
                className="w-32 rounded-lg bg-obsidian-950/90 border border-slate-700/80 px-2.5 py-1.5 text-xs font-mono text-slate-100 focus:outline-none focus:border-cyan-400"
              />
            </div>

            <span
              data-testid="advisory-only-badge"
              className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-3 py-1.5 text-[11px] font-mono text-cyan-200"
            >
              <Info className="h-3.5 w-3.5" />
              Advisory Only • No Auto-Pit Executed
            </span>
          </div>
        </div>
      </section>

      {error && (
        <div
          role="alert"
          className="flex items-center gap-2 rounded-xl border border-orange-500/40 bg-orange-500/10 px-4 py-3 text-xs text-orange-200"
        >
          <AlertTriangle className="h-4 w-4 shrink-0 text-orange-400" />
          <span>{error}</span>
        </div>
      )}

      {/* Pit Wall Condition Strip */}
      <section className="panel-surface rounded-xl p-5 border border-slate-800/80">
        <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-200 mb-3.5">
          Pit Wall Race Status
        </h3>
        {loading && !strategyData ? (
          <div className="text-xs text-slate-400 py-4">
            Evaluating race telemetry and pit strategy...
          </div>
        ) : (
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
            <div className="rounded-lg bg-obsidian-950/80 border border-slate-800 p-3">
              <div className="text-[11px] uppercase tracking-wider text-slate-400">
                Race Condition
              </div>
              <div className="text-sm font-mono font-bold text-white mt-1" data-testid="pit-race-condition">
                {raceCondition}
              </div>
              <div className="text-[11px] font-mono text-slate-400 mt-0.5">
                Feed: {freshness.status || "NO_DATA"}
                {freshness.age_seconds !== null && freshness.age_seconds !== undefined
                  ? ` (${freshness.age_seconds}s)`
                  : ""}
              </div>
            </div>

            <div className="rounded-lg bg-obsidian-950/80 border border-slate-800 p-3">
              <div className="text-[11px] uppercase tracking-wider text-slate-400">
                Lap Progress
              </div>
              <div className="text-sm font-mono font-bold text-cyan-300 mt-1 tabular-nums">
                {progress.current_lap ? `Lap ${progress.current_lap}` : "Insufficient data"}
              </div>
              <div className="text-[11px] font-mono text-slate-400 mt-0.5">
                Completed: {progress.completed_laps ?? 0}
              </div>
            </div>

            <div className="rounded-lg bg-obsidian-950/80 border border-slate-800 p-3">
              <div className="text-[11px] uppercase tracking-wider text-slate-400">
                Fuel Endurance (Est.)
              </div>
              <div className="text-sm font-mono font-bold text-emerald-300 mt-1 tabular-nums" data-testid="fuel-endurance-value">
                {fuel.estimated_laps_remaining !== null && fuel.estimated_laps_remaining !== undefined
                  ? `~${Number(fuel.estimated_laps_remaining).toFixed(2)} laps`
                  : "Insufficient data"}
              </div>
              <div className="text-[11px] font-mono text-slate-400 mt-0.5">
                {fuel.avg_fuel_per_lap_litres !== null && fuel.avg_fuel_per_lap_litres !== undefined
                  ? `${Number(fuel.avg_fuel_per_lap_litres).toFixed(2)} L/lap`
                  : "Awaiting 1 completed lap"}
              </div>
            </div>

            <div className="rounded-lg bg-obsidian-950/80 border border-slate-800 p-3">
              <div className="text-[11px] uppercase tracking-wider text-slate-400">
                Remaining Distance
              </div>
              <div className="text-sm font-mono font-bold text-slate-100 mt-1 tabular-nums" data-testid="remaining-distance-value">
                {progress.remaining_distance_known && progress.remaining_laps !== null
                  ? `${progress.remaining_laps} lap${progress.remaining_laps === 1 ? "" : "s"}`
                  : "Insufficient data"}
              </div>
              <div className="text-[11px] font-mono text-slate-400 mt-0.5">
                {progress.target_total_laps
                  ? `Target: ${progress.target_total_laps} laps`
                  : "Target distance unknown"}
              </div>
            </div>

            <div className="rounded-lg bg-obsidian-950/80 border border-slate-800 p-3">
              <div className="text-[11px] uppercase tracking-wider text-slate-400">
                Tyre Condition
              </div>
              <div className={`text-sm font-mono font-bold mt-1 ${conditionColor(tyre.status)}`}>
                {tyre.status || "INSUFFICIENT_DATA"}
              </div>
              <div className="text-[11px] font-mono text-slate-400 mt-0.5">
                {tyre.hottest_tyre
                  ? `Max ${tyre.hottest_tyre.position}: ${tyre.hottest_tyre.temp_c} °C`
                  : "No tyre readings"}
              </div>
            </div>

            <div className="rounded-lg bg-obsidian-950/80 border border-slate-800 p-3">
              <div className="text-[11px] uppercase tracking-wider text-slate-400">
                Brake Condition
              </div>
              <div className={`text-sm font-mono font-bold mt-1 ${conditionColor(brake.status)}`}>
                {brake.status || "INSUFFICIENT_DATA"}
              </div>
              <div className="text-[11px] font-mono text-slate-400 mt-0.5">
                {brake.brake_temp_c !== null && brake.brake_temp_c !== undefined
                  ? `${brake.brake_temp_c} °C`
                  : "No brake readings"}
              </div>
            </div>
          </div>
        )}
      </section>

      {/* Pit Stop Recommendation Card */}
      <section className={`panel-surface rounded-xl p-5 border ${styles.card}`} data-testid="pit-recommendation-card">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div className="flex items-center gap-2.5">
            <ShieldAlert className="h-4 w-4 text-cyan-400" />
            <h3 className="text-sm font-semibold uppercase tracking-wider text-white">
              Pit-Stop Recommendation Plan
            </h3>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <span
              data-testid="pit-decision-badge"
              className={`rounded-lg border px-3 py-1 text-xs font-mono font-bold tracking-wider ${styles.badge}`}
            >
              {decision}
            </span>
            <span className="rounded-lg border border-slate-700 bg-obsidian-950/80 px-2.5 py-1 text-[11px] font-mono text-slate-300">
              Urgency: {rec.urgency || "NONE"} • Priority: {rec.priority || "P4"}
            </span>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
          <div className="lg:col-span-7 space-y-3">
            <div className="rounded-lg bg-obsidian-950/80 border border-slate-800 p-3.5">
              <div className="text-[11px] uppercase tracking-wider text-slate-400 mb-1.5">
                Strategy Reasoning (Observed Data)
              </div>
              <ul className="space-y-1 text-xs text-slate-200 list-disc list-inside" data-testid="pit-reasons-list">
                {(rec.reasons || ["Insufficient data."]).map((reason, idx) => (
                  <li key={`${idx}-${reason.slice(0, 16)}`}>{reason}</li>
                ))}
              </ul>
            </div>

            <div className="rounded-lg bg-obsidian-950/80 border border-slate-800 p-3.5">
              <div className="flex items-center gap-1.5 text-[11px] uppercase tracking-wider text-cyan-300 mb-1">
                <CheckCircle2 className="h-3.5 w-3.5" />
                <span>Suggested Next Action (Recommendation Only)</span>
              </div>
              <p className="text-xs text-slate-200" data-testid="pit-next-action">
                {rec.suggested_next_action || "Insufficient data."}
              </p>
            </div>
          </div>

          <div className="lg:col-span-5 space-y-2.5">
            <div className="rounded-lg bg-obsidian-950/80 border border-slate-800 p-3 text-xs">
              <div className="flex items-center gap-1.5 text-[11px] uppercase tracking-wider text-slate-400 mb-1">
                <Thermometer className="h-3.5 w-3.5 text-cyan-400" />
                <span>Recommended Tyre Service</span>
              </div>
              <p className="text-slate-200">{rec.services?.tyre_service || "Insufficient data."}</p>
            </div>

            <div className="rounded-lg bg-obsidian-950/80 border border-slate-800 p-3 text-xs">
              <div className="flex items-center gap-1.5 text-[11px] uppercase tracking-wider text-slate-400 mb-1">
                <Fuel className="h-3.5 w-3.5 text-emerald-400" />
                <span>Fuel Service Recommendation</span>
              </div>
              <p className="text-slate-200">{rec.services?.fuel_service || "Insufficient data."}</p>
            </div>

            <div className="rounded-lg bg-obsidian-950/80 border border-slate-800 p-3 text-xs">
              <div className="flex items-center gap-1.5 text-[11px] uppercase tracking-wider text-slate-400 mb-1">
                <Wrench className="h-3.5 w-3.5 text-orange-400" />
                <span>Brake Inspection Recommendation</span>
              </div>
              <p className="text-slate-200">{rec.services?.brake_inspection || "Insufficient data."}</p>
            </div>
          </div>
        </div>

        {/* Observed Telemetry Snapshot */}
        {observed && (
          <div className="mt-4 pt-3.5 border-t border-slate-800/80 grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs font-mono">
            <div>
              <span className="text-slate-400">Fuel: </span>
              <span className="text-emerald-300">{observed.fuel_litres} L</span>
            </div>
            <div>
              <span className="text-slate-400">Hottest Tyre: </span>
              <span className="text-cyan-300">
                {observed.hottest_tyre?.position} ({observed.hottest_tyre?.temp_c} °C)
              </span>
            </div>
            <div>
              <span className="text-slate-400">Brake Temp: </span>
              <span className="text-orange-300">{observed.brake_temp_c} °C</span>
            </div>
            <div>
              <span className="text-slate-400">Speed / Lap: </span>
              <span className="text-white">
                {observed.speed_kmh} km/h • L{observed.lap_number}
              </span>
            </div>
          </div>
        )}
      </section>

      {/* Fuel, Tyre & Brake Strategy Details */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <section className="panel-surface rounded-xl p-4 border border-slate-800/80">
          <div className="flex items-center gap-2 mb-2">
            <Fuel className="h-4 w-4 text-emerald-400" />
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-200">
              Fuel Strategy
            </h3>
          </div>
          <p className="text-xs text-slate-300 leading-relaxed">{fuel.note || "Insufficient data."}</p>
          {fuel.conservation_recommended && (
            <div className="mt-2.5 rounded border border-orange-500/40 bg-orange-500/10 px-2.5 py-1.5 text-[11px] text-orange-200">
              Fuel conservation recommended (lift-and-coast / lean engine map).
            </div>
          )}
        </section>

        <section className="panel-surface rounded-xl p-4 border border-slate-800/80">
          <div className="flex items-center gap-2 mb-2">
            <Thermometer className="h-4 w-4 text-cyan-400" />
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-200">
              Tyre Strategy
            </h3>
          </div>
          <p className="text-xs text-slate-300 leading-relaxed">{tyre.summary || "Insufficient data."}</p>
          {tyre.temps_c && (
            <div className="mt-2.5 grid grid-cols-2 gap-1.5 font-mono text-[11px] text-slate-300">
              <div>FL: {tyre.temps_c.front_left} °C</div>
              <div>FR: {tyre.temps_c.front_right} °C</div>
              <div>RL: {tyre.temps_c.rear_left} °C</div>
              <div>RR: {tyre.temps_c.rear_right} °C</div>
            </div>
          )}
        </section>

        <section className="panel-surface rounded-xl p-4 border border-slate-800/80">
          <div className="flex items-center gap-2 mb-2">
            <Flame className="h-4 w-4 text-orange-400" />
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-200">
              Brake Strategy
            </h3>
          </div>
          <p className="text-xs text-slate-300 leading-relaxed">{brake.summary || "Insufficient data."}</p>
        </section>
      </div>

      {/* Strategy Recommendation History */}
      <section className="panel-surface rounded-xl p-5 border border-slate-800/80">
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <History className="h-4 w-4 text-cyan-400" />
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-200">
              Recent Strategy History
            </h3>
          </div>
          <span className="text-[11px] font-mono text-slate-400">
            {history.length} event{history.length === 1 ? "" : "s"}
          </span>
        </div>

        {history.length === 0 ? (
          <div
            data-testid="strategy-history-empty"
            className="rounded-lg border border-dashed border-slate-700/80 bg-obsidian-950/50 p-6 text-center text-xs text-slate-400"
          >
            No strategy history recorded yet for this race.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs" data-testid="strategy-history-table">
              <thead className="border-b border-slate-800 text-[11px] uppercase tracking-wider text-slate-400">
                <tr>
                  <th className="py-2 pr-3">Lap</th>
                  <th className="py-2 pr-3">Decision</th>
                  <th className="py-2 pr-3">Urgency</th>
                  <th className="py-2 pr-3">Fuel</th>
                  <th className="py-2 pr-3">Max Tyre</th>
                  <th className="py-2 pr-3">Brake</th>
                  <th className="py-2">Reason</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {history.map((item) => (
                  <tr key={item.id} className="text-slate-300">
                    <td className="py-2 pr-3 font-mono">{item.lap_number ?? "—"}</td>
                    <td className="py-2 pr-3 font-mono font-semibold text-cyan-300">
                      {item.decision}
                    </td>
                    <td className="py-2 pr-3 font-mono">{item.urgency}</td>
                    <td className="py-2 pr-3 font-mono">
                      {item.fuel_litres !== null && item.fuel_litres !== undefined
                        ? `${item.fuel_litres} L`
                        : "—"}
                    </td>
                    <td className="py-2 pr-3 font-mono">
                      {item.hottest_tyre_temp !== null && item.hottest_tyre_temp !== undefined
                        ? `${item.hottest_tyre_temp} °C`
                        : "—"}
                    </td>
                    <td className="py-2 pr-3 font-mono">
                      {item.brake_temp_c !== null && item.brake_temp_c !== undefined
                        ? `${item.brake_temp_c} °C`
                        : "—"}
                    </td>
                    <td className="py-2 text-slate-300">{item.reason_summary}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
