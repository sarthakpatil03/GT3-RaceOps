import React from "react";
import { Gauge, Fuel, Thermometer, Timer } from "lucide-react";

function toFiniteNumber(value) {
  if (value === null || value === undefined || typeof value === "boolean") {
    return null;
  }
  const num = Number(value);
  return Number.isFinite(num) ? num : null;
}

function formatNumber(value, decimals = 1) {
  const num = toFiniteNumber(value);
  return num === null ? "—" : num.toFixed(decimals);
}

function clampPercent(value) {
  const num = toFiniteNumber(value);
  return num === null ? 0 : Math.min(100, Math.max(0, num));
}

function TyreCard({ label, temp }) {
  const num = toFiniteNumber(temp);
  const isHot = num !== null && num >= 105;
  const isWarm = num !== null && num >= 98 && num < 105;

  const badgeClass = isHot
    ? "border-orange-500/60 bg-orange-500/15 text-orange-300"
    : isWarm
    ? "border-blue-400/40 bg-blue-500/15 text-blue-200"
    : "border-cyan-500/30 bg-cyan-500/10 text-cyan-200";

  return (
    <div className={`rounded-lg border px-3 py-2.5 ${badgeClass}`}>
      <div className="flex items-center justify-between text-[11px] uppercase tracking-wider opacity-80">
        <span>{label}</span>
        <span>°C</span>
      </div>
      <div className="text-lg font-mono font-bold tabular-nums mt-0.5">
        {formatNumber(temp, 1)}
      </div>
    </div>
  );
}

export default function LiveTelemetryGrid({ telemetry, loading }) {
  return (
    <section className="panel-surface rounded-xl p-5 border border-slate-800/80">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <Gauge className="h-4 w-4 text-cyan-400" />
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-200">
            Live Vehicle Telemetry
          </h2>
        </div>
        {telemetry?.recorded_at && (
          <span className="text-[11px] font-mono text-slate-400">
            Packet #{telemetry.id} •{" "}
            {new Date(telemetry.recorded_at).toLocaleTimeString()}
          </span>
        )}
      </div>

      {loading && !telemetry ? (
        <div className="rounded-lg border border-slate-800 bg-obsidian-950/60 p-8 text-center text-xs text-slate-400">
          Connecting to APEX-01 telemetry stream...
        </div>
      ) : !telemetry ? (
        <div
          className="rounded-lg border border-dashed border-slate-700/80 bg-obsidian-950/50 p-8 text-center"
          data-testid="telemetry-empty-state"
        >
          <p className="text-sm font-medium text-slate-300">
            No Telemetry Available
          </p>
          <p className="text-xs text-slate-400 mt-1">
            Start a race session and run the APEX-01 simulator to view live car data.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 xl:grid-cols-12 gap-4">
          {/* Primary Powertrain & Timing KPIs */}
          <div className="xl:col-span-7 grid grid-cols-2 sm:grid-cols-3 gap-3">
            <div className="rounded-lg bg-obsidian-950/80 border border-slate-800 p-3.5">
              <div className="text-[11px] uppercase tracking-wider text-slate-400">
                Speed
              </div>
              <div className="mt-1 flex items-baseline gap-1.5">
                <span className="text-2xl font-mono font-bold text-cyan-300 tabular-nums">
                  {formatNumber(telemetry.speed_kmh, 1)}
                </span>
                <span className="text-xs text-slate-400">km/h</span>
              </div>
            </div>

            <div className="rounded-lg bg-obsidian-950/80 border border-slate-800 p-3.5">
              <div className="text-[11px] uppercase tracking-wider text-slate-400">
                Engine RPM
              </div>
              <div className="mt-1 flex items-baseline gap-1.5">
                <span className="text-2xl font-mono font-bold text-blue-300 tabular-nums">
                  {formatNumber(telemetry.rpm, 0)}
                </span>
                <span className="text-xs text-slate-400">rpm</span>
              </div>
            </div>

            <div className="rounded-lg bg-obsidian-950/80 border border-slate-800 p-3.5">
              <div className="text-[11px] uppercase tracking-wider text-slate-400">
                Gear
              </div>
              <div className="mt-1 flex items-baseline gap-1.5">
                <span className="text-2xl font-mono font-bold text-white tabular-nums">
                  {toFiniteNumber(telemetry.gear) === null ? "—" : `G${toFiniteNumber(telemetry.gear)}`}
                </span>
                <span className="text-xs text-slate-400">/ 6</span>
              </div>
            </div>

            <div className="rounded-lg bg-obsidian-950/80 border border-slate-800 p-3.5">
              <div className="flex items-center gap-1.5 text-[11px] uppercase tracking-wider text-slate-400">
                <Timer className="h-3 w-3 text-cyan-400" />
                <span>Lap</span>
              </div>
              <div className="mt-1 flex items-baseline gap-2">
                <span className="text-xl font-mono font-bold text-white tabular-nums">
                  {toFiniteNumber(telemetry.lap_number) === null ? "—" : `#${toFiniteNumber(telemetry.lap_number)}`}
                </span>
                <span className="text-xs font-mono text-cyan-300 tabular-nums">
                  {formatNumber(telemetry.lap_time_seconds, 2)}s
                </span>
              </div>
            </div>

            <div className="rounded-lg bg-obsidian-950/80 border border-slate-800 p-3.5">
              <div className="flex items-center gap-1.5 text-[11px] uppercase tracking-wider text-slate-400">
                <Fuel className="h-3 w-3 text-cyan-400" />
                <span>Fuel Remaining</span>
              </div>
              <div className="mt-1 flex items-baseline gap-1.5">
                <span
                  className={`text-xl font-mono font-bold tabular-nums ${
                    toFiniteNumber(telemetry.fuel_litres) !== null &&
                    toFiniteNumber(telemetry.fuel_litres) < 15
                      ? "text-orange-400"
                      : "text-emerald-300"
                  }`}
                >
                  {formatNumber(telemetry.fuel_litres, 2)}
                </span>
                <span className="text-xs text-slate-400">L</span>
              </div>
            </div>

            <div className="rounded-lg bg-obsidian-950/80 border border-slate-800 p-3.5">
              <div className="flex items-center gap-1.5 text-[11px] uppercase tracking-wider text-slate-400">
                <Thermometer className="h-3 w-3 text-orange-400" />
                <span>Brake Temp</span>
              </div>
              <div className="mt-1 flex items-baseline gap-1.5">
                <span
                  className={`text-xl font-mono font-bold tabular-nums ${
                    toFiniteNumber(telemetry.brake_temp) !== null &&
                    toFiniteNumber(telemetry.brake_temp) >= 720
                      ? "text-orange-400"
                      : "text-slate-100"
                  }`}
                >
                  {formatNumber(telemetry.brake_temp, 1)}
                </span>
                <span className="text-xs text-slate-400">°C</span>
              </div>
            </div>

            {/* Pedal Bars */}
            <div className="col-span-2 sm:col-span-3 rounded-lg bg-obsidian-950/80 border border-slate-800 p-3.5 space-y-2.5">
              <div>
                <div className="flex justify-between text-[11px] uppercase tracking-wider mb-1">
                  <span className="text-slate-400">Throttle</span>
                  <span className="font-mono text-cyan-300 tabular-nums">
                    {formatNumber(telemetry.throttle_percent, 1)}%
                  </span>
                </div>
                <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                  <div
                    className="h-full bg-gradient-to-r from-blue-500 to-cyan-400 transition-all duration-300"
                    style={{ width: `${clampPercent(telemetry.throttle_percent)}%` }}
                  />
                </div>
              </div>
              <div>
                <div className="flex justify-between text-[11px] uppercase tracking-wider mb-1">
                  <span className="text-slate-400">Brake Pressure</span>
                  <span className="font-mono text-orange-300 tabular-nums">
                    {formatNumber(telemetry.brake_percent, 1)}%
                  </span>
                </div>
                <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                  <div
                    className="h-full bg-orange-500 transition-all duration-300"
                    style={{ width: `${clampPercent(telemetry.brake_percent)}%` }}
                  />
                </div>
              </div>
            </div>
          </div>

          {/* 4-Wheel Tyre Thermal Matrix */}
          <div className="xl:col-span-5 rounded-lg bg-obsidian-950/80 border border-slate-800 p-4 flex flex-col justify-between">
            <div className="flex items-center justify-between mb-3">
              <span className="text-[11px] uppercase tracking-wider text-slate-400 font-semibold">
                Tyre Surface Temperatures
              </span>
              <span className="text-[11px] font-mono text-slate-400">
                4-Corner Slick
              </span>
            </div>
            <div className="grid grid-cols-2 gap-3 my-auto">
              <TyreCard label="Front Left" temp={telemetry.front_left_tyre_temp} />
              <TyreCard label="Front Right" temp={telemetry.front_right_tyre_temp} />
              <TyreCard label="Rear Left" temp={telemetry.rear_left_tyre_temp} />
              <TyreCard label="Rear Right" temp={telemetry.rear_right_tyre_temp} />
            </div>
            <div className="mt-3 pt-2.5 border-t border-slate-800/80 flex justify-between text-[11px] text-slate-400">
              <span>Nominal: 75–100 °C</span>
              <span className="text-orange-300">Hot: &ge;105 °C</span>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
