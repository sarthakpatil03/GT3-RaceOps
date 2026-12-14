import React, { useState } from "react";
import { Flag, Play, Square, AlertCircle, Loader2 } from "lucide-react";

export default function RaceControlPanel({
  race,
  backendConnected,
  actionLoading,
  actionError,
  onStartRace,
  onFinishRace,
}) {
  const [raceName, setRaceName] = useState("Apex GT3 Endurance Simulation");
  const [trackName, setTrackName] = useState("Circuit de Spa-Francorchamps");

  const isActive = race?.status === "active";

  const handleStart = async (e) => {
    e.preventDefault();
    if (isActive || actionLoading || !backendConnected) return;
    await onStartRace({ name: raceName, trackName });
  };

  const handleFinish = async () => {
    if (!isActive || actionLoading || !backendConnected) return;
    await onFinishRace();
  };

  return (
    <section className="panel-surface rounded-xl p-5 border border-slate-800/80">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <div className="flex items-center gap-2">
          <Flag className="h-4 w-4 text-cyan-400" />
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-200">
            Race Control
          </h2>
        </div>
        {race && (
          <span className="text-xs font-mono text-cyan-300 bg-cyan-500/10 border border-cyan-500/30 px-2.5 py-0.5 rounded">
            Session #{race.id}
          </span>
        )}
      </div>

      {actionError && (
        <div
          role="alert"
          className="mb-4 flex items-start gap-2 rounded-lg border border-orange-500/40 bg-orange-500/10 px-3 py-2 text-xs text-orange-200"
        >
          <AlertCircle className="h-4 w-4 shrink-0 text-orange-400 mt-0.5" />
          <span>{actionError}</span>
        </div>
      )}

      {isActive && race ? (
        <div className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 rounded-lg bg-obsidian-950/70 border border-slate-800 p-3.5">
            <div>
              <div className="text-[11px] uppercase tracking-wider text-slate-400">
                Active Event
              </div>
              <div className="text-sm font-semibold text-white mt-0.5">
                {race.name}
              </div>
            </div>
            <div>
              <div className="text-[11px] uppercase tracking-wider text-slate-400">
                Circuit
              </div>
              <div className="text-sm font-medium text-slate-200 mt-0.5">
                {race.track_name}
              </div>
            </div>
            <div className="flex sm:justify-end gap-6">
              <div>
                <div className="text-[11px] uppercase tracking-wider text-slate-400">
                  Samples
                </div>
                <div className="text-sm font-mono font-semibold text-cyan-300 tabular-nums mt-0.5">
                  {race.telemetry_count ?? 0}
                </div>
              </div>
              <div>
                <div className="text-[11px] uppercase tracking-wider text-slate-400">
                  Laps Logged
                </div>
                <div className="text-sm font-mono font-semibold text-blue-300 tabular-nums mt-0.5">
                  {race.lap_count ?? 0}
                </div>
              </div>
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="text-xs text-slate-400">
              Started{" "}
              <span className="font-mono text-slate-300">
                {race.started_at ? new Date(race.started_at).toLocaleTimeString() : "—"}
              </span>{" "}
              • Car <span className="font-mono text-cyan-300">{race.car_id}</span>
            </p>
            <div className="flex items-center gap-2.5">
              <button
                type="button"
                disabled
                title="Finish the current race before starting another"
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800/50 px-3.5 py-2 text-xs font-semibold text-slate-500 cursor-not-allowed"
              >
                <Play className="h-3.5 w-3.5" />
                Start Race
              </button>
              <button
                type="button"
                onClick={handleFinish}
                disabled={actionLoading || !backendConnected}
                className="inline-flex items-center gap-1.5 rounded-lg border border-orange-500/50 bg-orange-500/15 hover:bg-orange-500/25 px-3.5 py-2 text-xs font-semibold text-orange-200 transition disabled:opacity-50"
              >
                {actionLoading ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Square className="h-3.5 w-3.5" />
                )}
                Finish Race
              </button>
            </div>
          </div>
        </div>
      ) : (
        <form onSubmit={handleStart} className="space-y-3">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label
                htmlFor="race-name-input"
                className="block text-[11px] uppercase tracking-wider text-slate-400 mb-1"
              >
                Race Name
              </label>
              <input
                id="race-name-input"
                type="text"
                value={raceName}
                onChange={(e) => setRaceName(e.target.value)}
                required
                className="w-full rounded-lg bg-obsidian-950/90 border border-slate-700/80 px-3 py-2 text-xs text-slate-100 focus:outline-none focus:border-cyan-400"
              />
            </div>
            <div>
              <label
                htmlFor="track-name-input"
                className="block text-[11px] uppercase tracking-wider text-slate-400 mb-1"
              >
                Circuit
              </label>
              <input
                id="track-name-input"
                type="text"
                value={trackName}
                onChange={(e) => setTrackName(e.target.value)}
                required
                className="w-full rounded-lg bg-obsidian-950/90 border border-slate-700/80 px-3 py-2 text-xs text-slate-100 focus:outline-none focus:border-cyan-400"
              />
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
            <p className="text-xs text-slate-400">
              No active race session. Start a session to accept APEX-01 telemetry.
            </p>
            <div className="flex items-center gap-2.5">
              <button
                type="submit"
                disabled={actionLoading || !backendConnected}
                className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-400/50 bg-cyan-500/15 hover:bg-cyan-500/25 px-4 py-2 text-xs font-semibold text-cyan-200 transition disabled:opacity-50"
              >
                {actionLoading ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Play className="h-3.5 w-3.5" />
                )}
                Start Race
              </button>
              <button
                type="button"
                disabled
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800/50 px-3.5 py-2 text-xs font-semibold text-slate-500 cursor-not-allowed"
              >
                <Square className="h-3.5 w-3.5" />
                Finish Race
              </button>
            </div>
          </div>
        </form>
      )}
    </section>
  );
}
