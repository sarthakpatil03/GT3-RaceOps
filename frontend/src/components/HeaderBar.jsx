import React from "react";
import { Activity, Flag, Radio, Wifi, WifiOff } from "lucide-react";

export default function HeaderBar({
  backendConnected,
  health,
  race,
  team,
  lastUpdated,
}) {
  const isRaceActive = race?.status === "active";
  const teamName = team?.name || "Apex Motorsport";
  const carId = team?.car_id || "APEX-01";

  return (
    <header className="panel-surface rounded-xl px-5 py-4 border border-slate-800/80">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex items-center gap-4">
          <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-cyan-500/10 border border-cyan-400/30 text-cyan-300">
            <Radio className="h-5 w-5" />
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2.5">
              <h1 className="text-lg font-bold tracking-wider uppercase text-white">
                GT3 RaceOps
              </h1>
              <span className="rounded bg-cyan-500/15 px-2 py-0.5 text-xs font-mono font-semibold text-cyan-300 border border-cyan-400/30">
                {carId}
              </span>
              <span className="text-xs font-medium uppercase tracking-widest text-slate-400">
                {teamName}
              </span>
            </div>
            <p className="text-xs text-slate-400 mt-0.5">
              Endurance Race Engineering &amp; Live Vehicle Telemetry Console
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div
            className={`flex items-center gap-2 rounded-lg px-3 py-1.5 text-xs font-medium border ${
              backendConnected
                ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-300"
                : "bg-orange-500/15 border-orange-500/40 text-orange-300"
            }`}
            data-testid="backend-status-badge"
          >
            {backendConnected ? (
              <Wifi className="h-3.5 w-3.5" />
            ) : (
              <WifiOff className="h-3.5 w-3.5" />
            )}
            <span>
              Backend: {backendConnected ? "Connected" : "Disconnected"}
            </span>
            {health?.database === "connected" && backendConnected && (
              <span className="text-emerald-400/80 font-mono">• DB OK</span>
            )}
          </div>

          <div
            className={`flex items-center gap-2 rounded-lg px-3 py-1.5 text-xs font-medium border ${
              isRaceActive
                ? "bg-blue-500/15 border-blue-400/40 text-cyan-200"
                : "bg-slate-800/80 border-slate-700 text-slate-300"
            }`}
            data-testid="race-status-badge"
          >
            {isRaceActive ? (
              <Activity className="h-3.5 w-3.5 text-cyan-300 animate-pulse" />
            ) : (
              <Flag className="h-3.5 w-3.5 text-slate-400" />
            )}
            <span>
              Race: {isRaceActive ? "ACTIVE" : "IDLE"}
            </span>
          </div>

          {lastUpdated && (
            <span className="text-[11px] font-mono text-slate-400 tabular-nums">
              Sync {lastUpdated.toLocaleTimeString()}
            </span>
          )}
        </div>
      </div>
    </header>
  );
}
