import React, { useState } from "react";
import {
  Activity,
  AlertCircle,
  CheckCircle2,
  Cpu,
  Flame,
  Fuel,
  Gauge,
  Loader2,
  Pause,
  Play,
  RotateCcw,
  Square,
  Terminal,
  Thermometer,
  Zap,
} from "lucide-react";

const SCENARIO_PRESETS = [
  {
    id: "NORMAL_RACE",
    label: "Normal Race",
    description: "Balanced GT3 tyre/brake temperatures and standard fuel consumption.",
    defaultRaceName: "Spa 3-Lap Normal Race",
    defaultLaps: 3,
    defaultSpeed: 15,
    icon: Gauge,
    accentClass: "border-cyan-500/30 hover:border-cyan-400/60 text-cyan-300",
  },
  {
    id: "TYRE_OVERHEATING",
    label: "Tyre Overheating",
    description: "Simulates excessive lateral thermal buildup pushing tyres past 105 °C.",
    defaultRaceName: "Tyre Overheating Incident Demo",
    defaultLaps: 2,
    defaultSpeed: 15,
    icon: Thermometer,
    accentClass: "border-orange-500/30 hover:border-orange-400/60 text-orange-300",
  },
  {
    id: "BRAKE_OVERHEATING",
    label: "Brake Overheating",
    description: "High braking thermal retention elevating brake discs past 720 °C.",
    defaultRaceName: "Brake Overheating Incident Demo",
    defaultLaps: 2,
    defaultSpeed: 15,
    icon: Flame,
    accentClass: "border-orange-500/30 hover:border-orange-400/60 text-orange-300",
  },
  {
    id: "LOW_FUEL",
    label: "Low Fuel",
    description: "Starts with critical fuel reserve (<= 13.5 L) and elevated fuel burn.",
    defaultRaceName: "Low Fuel Stint Demo",
    defaultLaps: 2,
    defaultSpeed: 15,
    icon: Fuel,
    accentClass: "border-indigo-400/30 hover:border-indigo-400/60 text-indigo-300",
  },
  {
    id: "PERFORMANCE_DEGRADATION",
    label: "Performance Degradation",
    description: "Reduced engine power (~82% pace), lower top speed, and slower lap times.",
    defaultRaceName: "Powertrain Degradation Demo",
    defaultLaps: 2,
    defaultSpeed: 15,
    icon: Zap,
    accentClass: "border-blue-400/30 hover:border-blue-400/60 text-blue-300",
  },
];

const INITIAL_FORM = {
  raceName: "Apex GT3 Endurance Simulation",
  laps: 3,
  speed: 15,
  incident: "NORMAL_RACE",
  finishRace: true,
};

function statusBadgeClasses(status) {
  switch (status) {
    case "RUNNING":
    case "STARTING":
      return "bg-cyan-500/15 border-cyan-400/40 text-cyan-200";
    case "PAUSED":
      return "bg-orange-500/15 border-orange-400/40 text-orange-200";
    case "COMPLETED":
      return "bg-emerald-500/15 border-emerald-400/40 text-emerald-200";
    case "FAILED":
      return "bg-red-500/15 border-red-400/40 text-red-200";
    case "STOPPED":
      return "bg-slate-700/60 border-slate-600 text-slate-200";
    default:
      return "bg-slate-800/80 border-slate-700 text-slate-300";
  }
}

export default function SimulationPage({
  simulation,
  backendConnected,
  actionLoading,
  actionError,
  onStartSimulation,
  onPauseSimulation,
  onResumeSimulation,
  onStopSimulation,
}) {
  const [form, setForm] = useState(INITIAL_FORM);
  const [validationError, setValidationError] = useState(null);

  const status = simulation?.status || "IDLE";
  const isRunning = status === "RUNNING" || status === "STARTING";
  const isPaused = status === "PAUSED";
  const isActive = isRunning || isPaused;

  const controls = simulation?.supported_controls || {
    start: !isActive,
    pause: isRunning,
    resume: isPaused,
    stop: isActive,
  };

  const applyPreset = (preset) => {
    setValidationError(null);
    setForm({
      raceName: preset.defaultRaceName,
      laps: preset.defaultLaps,
      speed: preset.defaultSpeed,
      incident: preset.id,
      finishRace: true,
    });
  };

  const handleResetForm = () => {
    setValidationError(null);
    setForm(INITIAL_FORM);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setValidationError(null);

    const trimmedName = form.raceName.trim();
    const lapsNum = Number(form.laps);
    const speedNum = Number(form.speed);

    if (!trimmedName) {
      setValidationError("Race name is required.");
      return;
    }
    if (!Number.isInteger(lapsNum) || lapsNum < 1 || lapsNum > 50) {
      setValidationError("Number of laps must be a whole number between 1 and 50.");
      return;
    }
    if (Number.isNaN(speedNum) || speedNum < 0 || speedNum > 100) {
      setValidationError("Simulation speed must be between 0 and 100.");
      return;
    }

    await onStartSimulation({
      raceName: trimmedName,
      laps: lapsNum,
      speed: speedNum,
      incident: form.incident,
      finishRace: form.finishRace,
    });
  };

  const logs = simulation?.logs || [];
  const metrics = simulation?.metrics || {};
  const lastResult = simulation?.last_result || null;
  const activeError = validationError || actionError || simulation?.error;

  return (
    <div className="space-y-5" data-testid="simulation-page">
      {/* Page Title & Live Status Banner */}
      <section className="panel-surface rounded-xl p-5 border border-slate-800/80">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-indigo-500/15 border border-indigo-400/30 text-indigo-300">
              <Cpu className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-base font-bold uppercase tracking-wider text-white">
                Simulation Control Center
              </h2>
              <p className="text-xs text-slate-400 mt-0.5">
                Configure and manage live APEX-01 endurance race scenarios directly from the console
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <span
              data-testid="simulation-status-badge"
              className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-mono font-semibold ${statusBadgeClasses(
                status
              )}`}
            >
              {isRunning && <Activity className="h-3.5 w-3.5 animate-pulse" />}
              <span>Status: {status}</span>
            </span>
            {simulation?.pid && (
              <span className="rounded-lg border border-slate-700 bg-obsidian-950/80 px-2.5 py-1.5 text-[11px] font-mono text-slate-400">
                PID {simulation.pid}
              </span>
            )}
          </div>
        </div>
      </section>

      {/* Quick-Launch Scenario Presets */}
      <section className="panel-surface rounded-xl p-5 border border-slate-800/80">
        <div className="flex items-center justify-between mb-3.5">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-200">
            Scenario Quick-Launch Presets
          </h3>
          <span className="text-[11px] text-slate-400">
            Click a scenario to load defaults into the configuration form
          </span>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          {SCENARIO_PRESETS.map((preset) => {
            const Icon = preset.icon;
            const selected = form.incident === preset.id;
            return (
              <button
                key={preset.id}
                type="button"
                onClick={() => applyPreset(preset)}
                data-testid={`preset-${preset.id}`}
                className={`text-left rounded-xl bg-obsidian-950/85 border p-3.5 transition ${
                  selected
                    ? "border-cyan-400/70 ring-1 ring-cyan-400/30"
                    : "border-slate-800 hover:border-slate-600"
                }`}
              >
                <div className="flex items-center justify-between gap-2 mb-1.5">
                  <Icon className={`h-4 w-4 ${preset.accentClass.split(" ").pop()}`} />
                  <span className="text-[10px] font-mono text-slate-400">
                    {preset.defaultLaps}L • {preset.defaultSpeed}x
                  </span>
                </div>
                <div className="text-xs font-semibold text-white">
                  {preset.label}
                </div>
                <p className="text-[11px] text-slate-400 mt-1 leading-relaxed">
                  {preset.description}
                </p>
              </button>
            );
          })}
        </div>
      </section>

      {/* Configuration & Controls + Live Monitoring */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        {/* Configuration & Controls */}
        <section className="xl:col-span-5 panel-surface rounded-xl p-5 border border-slate-800/80">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-200 mb-4">
            Race Configuration &amp; Controls
          </h3>

          {activeError && (
            <div
              role="alert"
              data-testid="simulation-error-alert"
              className="mb-4 flex items-start gap-2 rounded-lg border border-orange-500/40 bg-orange-500/10 px-3 py-2.5 text-xs text-orange-200"
            >
              <AlertCircle className="h-4 w-4 shrink-0 text-orange-400 mt-0.5" />
              <span>{activeError}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label
                htmlFor="sim-race-name"
                className="block text-[11px] uppercase tracking-wider text-slate-400 mb-1"
              >
                Race Name
              </label>
              <input
                id="sim-race-name"
                type="text"
                maxLength={120}
                value={form.raceName}
                onChange={(e) => setForm({ ...form, raceName: e.target.value })}
                disabled={isActive}
                className="w-full rounded-lg bg-obsidian-950/90 border border-slate-700/80 px-3 py-2 text-xs text-slate-100 focus:outline-none focus:border-cyan-400 disabled:opacity-60"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label
                  htmlFor="sim-laps"
                  className="block text-[11px] uppercase tracking-wider text-slate-400 mb-1"
                >
                  Number of Laps (1–50)
                </label>
                <input
                  id="sim-laps"
                  type="number"
                  min={1}
                  max={50}
                  step={1}
                  value={form.laps}
                  onChange={(e) => setForm({ ...form, laps: e.target.value })}
                  disabled={isActive}
                  className="w-full rounded-lg bg-obsidian-950/90 border border-slate-700/80 px-3 py-2 text-xs font-mono text-slate-100 focus:outline-none focus:border-cyan-400 disabled:opacity-60"
                />
              </div>

              <div>
                <label
                  htmlFor="sim-speed"
                  className="block text-[11px] uppercase tracking-wider text-slate-400 mb-1"
                >
                  Simulation Speed (0–100x)
                </label>
                <input
                  id="sim-speed"
                  type="number"
                  min={0}
                  max={100}
                  step={0.5}
                  value={form.speed}
                  onChange={(e) => setForm({ ...form, speed: e.target.value })}
                  disabled={isActive}
                  className="w-full rounded-lg bg-obsidian-950/90 border border-slate-700/80 px-3 py-2 text-xs font-mono text-slate-100 focus:outline-none focus:border-cyan-400 disabled:opacity-60"
                />
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-1.5">
              <span className="text-[11px] text-slate-400 mr-1">Speed presets:</span>
              {[1, 10, 15, 25, 0].map((spd) => (
                <button
                  key={spd}
                  type="button"
                  disabled={isActive}
                  onClick={() => setForm({ ...form, speed: spd })}
                  className={`rounded border px-2 py-0.5 text-[11px] font-mono transition disabled:opacity-50 ${
                    Number(form.speed) === spd
                      ? "border-cyan-400/50 bg-cyan-500/15 text-cyan-200"
                      : "border-slate-700 bg-obsidian-950 text-slate-400 hover:text-slate-200"
                  }`}
                >
                  {spd === 0 ? "Max (0)" : `${spd}x`}
                </button>
              ))}
            </div>

            <div>
              <label
                htmlFor="sim-incident"
                className="block text-[11px] uppercase tracking-wider text-slate-400 mb-1"
              >
                Incident / Scenario
              </label>
              <select
                id="sim-incident"
                value={form.incident}
                onChange={(e) => setForm({ ...form, incident: e.target.value })}
                disabled={isActive}
                className="w-full rounded-lg bg-obsidian-950/90 border border-slate-700/80 px-3 py-2 text-xs font-mono text-slate-100 focus:outline-none focus:border-cyan-400 disabled:opacity-60"
              >
                {SCENARIO_PRESETS.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.id}
                  </option>
                ))}
              </select>
            </div>

            <label className="flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
              <input
                type="checkbox"
                checked={form.finishRace}
                onChange={(e) => setForm({ ...form, finishRace: e.target.checked })}
                disabled={isActive}
                className="rounded border-slate-600 bg-obsidian-950 text-cyan-400 focus:ring-cyan-400"
              />
              <span>Automatically mark race finished when target laps complete</span>
            </label>

            {/* Primary Controls */}
            <div className="pt-2 flex flex-wrap gap-2.5">
              <button
                type="submit"
                disabled={!controls.start || actionLoading || !backendConnected}
                data-testid="sim-start-btn"
                className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-400/50 bg-cyan-500/15 hover:bg-cyan-500/25 px-4 py-2 text-xs font-semibold text-cyan-200 transition disabled:opacity-40 disabled:cursor-not-allowed"
              >
                {actionLoading && !isActive ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Play className="h-3.5 w-3.5" />
                )}
                Start Simulation
              </button>

              <button
                type="button"
                onClick={onPauseSimulation}
                disabled={!controls.pause || actionLoading || !backendConnected}
                data-testid="sim-pause-btn"
                className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-400/40 bg-indigo-500/15 hover:bg-indigo-500/25 px-3.5 py-2 text-xs font-semibold text-indigo-200 transition disabled:opacity-40 disabled:cursor-not-allowed"
              >
                <Pause className="h-3.5 w-3.5" />
                Pause
              </button>

              <button
                type="button"
                onClick={onResumeSimulation}
                disabled={!controls.resume || actionLoading || !backendConnected}
                data-testid="sim-resume-btn"
                className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-400/40 bg-emerald-500/15 hover:bg-emerald-500/25 px-3.5 py-2 text-xs font-semibold text-emerald-200 transition disabled:opacity-40 disabled:cursor-not-allowed"
              >
                <Play className="h-3.5 w-3.5" />
                Resume
              </button>

              <button
                type="button"
                onClick={onStopSimulation}
                disabled={!controls.stop || actionLoading || !backendConnected}
                data-testid="sim-stop-btn"
                className="inline-flex items-center gap-1.5 rounded-lg border border-orange-500/50 bg-orange-500/15 hover:bg-orange-500/25 px-3.5 py-2 text-xs font-semibold text-orange-200 transition disabled:opacity-40 disabled:cursor-not-allowed"
              >
                <Square className="h-3.5 w-3.5" />
                Stop
              </button>

              <button
                type="button"
                onClick={handleResetForm}
                disabled={isActive || actionLoading}
                data-testid="sim-reset-btn"
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800/60 hover:bg-slate-800 px-3 py-2 text-xs font-semibold text-slate-300 transition disabled:opacity-40 disabled:cursor-not-allowed"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                Reset Form
              </button>
            </div>
          </form>
        </section>

        {/* Live Simulation Monitoring & Execution Logs */}
        <section className="xl:col-span-7 panel-surface rounded-xl p-5 border border-slate-800/80 flex flex-col gap-4">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-200">
              Simulation Monitoring
            </h3>
            {simulation?.config?.incident && (
              <span className="rounded bg-obsidian-950 border border-slate-700 px-2 py-0.5 text-[11px] font-mono text-cyan-300">
                {simulation.config.incident}
              </span>
            )}
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div className="rounded-lg bg-obsidian-950/80 border border-slate-800 p-3">
              <div className="text-[11px] uppercase tracking-wider text-slate-400">
                Current Lap
              </div>
              <div className="text-lg font-mono font-bold text-white tabular-nums mt-0.5">
                {metrics.current_lap ?? "—"}
                {simulation?.config?.laps ? (
                  <span className="text-xs text-slate-400 font-normal">
                    {" "}
                    / {simulation.config.laps}
                  </span>
                ) : null}
              </div>
            </div>

            <div className="rounded-lg bg-obsidian-950/80 border border-slate-800 p-3">
              <div className="text-[11px] uppercase tracking-wider text-slate-400">
                Samples Generated
              </div>
              <div className="text-lg font-mono font-bold text-cyan-300 tabular-nums mt-0.5">
                {metrics.telemetry_samples ?? 0}
              </div>
            </div>

            <div className="rounded-lg bg-obsidian-950/80 border border-slate-800 p-3">
              <div className="text-[11px] uppercase tracking-wider text-slate-400">
                Sent / Failed
              </div>
              <div className="text-lg font-mono font-bold tabular-nums mt-0.5">
                <span className="text-emerald-300">
                  {metrics.sent_count ?? 0}
                </span>
                <span className="text-slate-500"> / </span>
                <span
                  className={
                    (metrics.failed_count ?? 0) > 0
                      ? "text-orange-400"
                      : "text-slate-300"
                  }
                >
                  {metrics.failed_count ?? 0}
                </span>
              </div>
            </div>

            <div className="rounded-lg bg-obsidian-950/80 border border-slate-800 p-3">
              <div className="text-[11px] uppercase tracking-wider text-slate-400">
                Race Session
              </div>
              <div className="text-xs font-semibold text-slate-200 truncate mt-1.5">
                {simulation?.config?.race_name || "No run yet"}
              </div>
            </div>
          </div>

          {/* Last Simulation Result */}
          {lastResult && (
            <div
              data-testid="last-simulation-result"
              className="rounded-lg bg-obsidian-950/80 border border-slate-800 p-3.5 text-xs"
            >
              <div className="flex items-center gap-1.5 font-semibold text-slate-200 mb-2">
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
                <span>Last Simulation Result</span>
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 font-mono text-[11px]">
                <div>
                  <span className="text-slate-400">State: </span>
                  <span className="text-cyan-300">
                    {lastResult.controller_state || status}
                  </span>
                </div>
                <div>
                  <span className="text-slate-400">Completed Laps: </span>
                  <span className="text-white">
                    {lastResult.completed_laps ?? metrics.completed_laps ?? 0}
                  </span>
                </div>
                <div>
                  <span className="text-slate-400">Sent: </span>
                  <span className="text-emerald-300">
                    {lastResult.sent_count ?? metrics.sent_count ?? 0}
                  </span>
                </div>
                <div>
                  <span className="text-slate-400">Exit Code: </span>
                  <span className="text-slate-200">
                    {lastResult.exit_code ?? "—"}
                  </span>
                </div>
              </div>
            </div>
          )}

          {/* Execution Logs */}
          <div className="flex-1 flex flex-col min-h-[220px]">
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center gap-1.5 text-[11px] uppercase tracking-wider text-slate-400 font-semibold">
                <Terminal className="h-3.5 w-3.5 text-cyan-400" />
                <span>Execution Logs (stdout / stderr)</span>
              </div>
              <span className="text-[11px] font-mono text-slate-500">
                {logs.length} line{logs.length === 1 ? "" : "s"}
              </span>
            </div>
            <div
              data-testid="simulation-logs"
              className="flex-1 max-h-64 overflow-y-auto rounded-lg bg-[#04070f] border border-slate-800/90 p-3 font-mono text-[11px] leading-relaxed text-slate-300"
            >
              {logs.length === 0 ? (
                <div className="text-slate-500">
                  No execution output yet. Configure a scenario and click Start Simulation.
                </div>
              ) : (
                logs.map((line, index) => (
                  <div
                    key={`${index}-${line.slice(0, 24)}`}
                    className={
                      line.startsWith("[ERROR]")
                        ? "text-orange-300"
                        : line.startsWith("[LAP")
                        ? "text-cyan-300"
                        : "text-slate-300"
                    }
                  >
                    {line}
                  </div>
                ))
              )}
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
