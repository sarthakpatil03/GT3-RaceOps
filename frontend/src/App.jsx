import React, { useCallback, useEffect, useState } from "react";
import { AlertTriangle } from "lucide-react";
import AnalyticsPanel from "./components/AnalyticsPanel";
import HeaderBar from "./components/HeaderBar";
import LiveTelemetryGrid from "./components/LiveTelemetryGrid";
import RaceControlPanel from "./components/RaceControlPanel";
import RaceStrategyPage from "./components/RaceStrategyPage";
import SidebarNav from "./components/SidebarNav";
import SimulationPage from "./components/SimulationPage";
import TeamCarPanel from "./components/TeamCarPanel";
import TelemetryCharts from "./components/TelemetryCharts";
import {
  fetchAnalyticsSummary,
  fetchCar,
  fetchCurrentRace,
  fetchHealth,
  fetchLatestTelemetry,
  fetchPitStrategy,
  fetchSimulationStatus,
  fetchTeam,
  fetchTelemetryHistory,
  finishRace,
  pauseSimulation,
  resumeSimulation,
  startRace,
  startSimulation,
  stopSimulation,
} from "./services/api";

const LIVE_POLL_MS = 1500;
const ANALYTICS_POLL_MS = 3000;
const SIMULATION_POLL_MS = 1000;

export default function App() {
  const [activeTab, setActiveTab] = useState("dashboard");
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  const [health, setHealth] = useState(null);
  const [backendConnected, setBackendConnected] = useState(false);
  const [connectionError, setConnectionError] = useState(null);

  const [team, setTeam] = useState(null);
  const [car, setCar] = useState(null);
  const [race, setRace] = useState(null);

  const [latestTelemetry, setLatestTelemetry] = useState(null);
  const [telemetryHistory, setTelemetryHistory] = useState([]);
  const [analyticsData, setAnalyticsData] = useState(null);

  const [simulation, setSimulation] = useState(null);
  const [simActionLoading, setSimActionLoading] = useState(false);
  const [simActionError, setSimActionError] = useState(null);

  const [pitStrategy, setPitStrategy] = useState(null);
  const [strategyLoading, setStrategyLoading] = useState(false);
  const [strategyError, setStrategyError] = useState(null);
  const [targetLapsInput, setTargetLapsInput] = useState("");

  const [initialLoading, setInitialLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [actionError, setActionError] = useState(null);
  const [lastUpdated, setLastUpdated] = useState(null);

  const loadMetadata = useCallback(async () => {
    try {
      const [healthRes, teamRes, carRes] = await Promise.all([
        fetchHealth(),
        fetchTeam(),
        fetchCar(),
      ]);
      setHealth(healthRes);
      setTeam(teamRes);
      setCar(carRes);
      setBackendConnected(true);
      setConnectionError(null);
    } catch (err) {
      setBackendConnected(false);
      setConnectionError(err.message);
    }
  }, []);

  const loadLiveTelemetry = useCallback(async () => {
    try {
      const raceRes = await fetchCurrentRace();
      const activeRace = raceRes.active ? raceRes.race : null;
      setRace(activeRace);

      const targetRaceId = activeRace?.id || null;
      const [latest, historyRes] = await Promise.all([
        fetchLatestTelemetry(targetRaceId),
        fetchTelemetryHistory({ page: 1, perPage: 60, raceId: targetRaceId }),
      ]);

      setLatestTelemetry(latest);
      const ordered = [...(historyRes?.items || [])].reverse();
      setTelemetryHistory(ordered);
      setBackendConnected(true);
      setConnectionError(null);
      setLastUpdated(new Date());
    } catch (err) {
      setBackendConnected(false);
      setConnectionError(err.message);
    } finally {
      setInitialLoading(false);
    }
  }, []);

  const loadAnalyticsAndHealth = useCallback(async () => {
    try {
      const [healthRes, summaryRes] = await Promise.all([
        fetchHealth(),
        fetchAnalyticsSummary(race?.id || null),
      ]);
      setHealth(healthRes);
      setAnalyticsData(summaryRes);
      setBackendConnected(true);
      setConnectionError(null);
    } catch (err) {
      setBackendConnected(false);
      setConnectionError(err.message);
    }
  }, [race?.id]);

  const loadSimulationStatus = useCallback(async () => {
    try {
      const simRes = await fetchSimulationStatus();
      setSimulation(simRes);
    } catch (err) {
      // Older or disconnected backend: avoid crashing Dashboard if simulation status fails
      if (err?.status === null) {
        setBackendConnected(false);
        setConnectionError(err.message);
      }
    }
  }, []);

  const loadPitStrategy = useCallback(async () => {
    const parsedTarget = Number(targetLapsInput);
    const validTarget =
      targetLapsInput.trim() !== "" && Number.isInteger(parsedTarget) && parsedTarget >= 1
        ? parsedTarget
        : null;
    try {
      const res = await fetchPitStrategy({
        raceId: race?.id || null,
        targetLaps: validTarget,
      });
      setPitStrategy(res);
      setStrategyError(null);
    } catch (err) {
      if (err?.status === null) {
        setBackendConnected(false);
        setConnectionError(err.message);
      } else {
        setStrategyError(err.message);
      }
    } finally {
      setStrategyLoading(false);
    }
  }, [race?.id, targetLapsInput]);

  useEffect(() => {
    loadMetadata();
    loadLiveTelemetry();
    loadAnalyticsAndHealth();
    loadSimulationStatus();
  }, [loadMetadata, loadLiveTelemetry, loadAnalyticsAndHealth, loadSimulationStatus]);

  useEffect(() => {
    if (activeTab !== "strategy") return undefined;
    setStrategyLoading(true);
    loadPitStrategy();
    const strategyTimer = setInterval(loadPitStrategy, LIVE_POLL_MS);
    return () => clearInterval(strategyTimer);
  }, [activeTab, loadPitStrategy]);

  useEffect(() => {
    const liveTimer = setInterval(loadLiveTelemetry, LIVE_POLL_MS);
    return () => clearInterval(liveTimer);
  }, [loadLiveTelemetry]);

  useEffect(() => {
    const analyticsTimer = setInterval(loadAnalyticsAndHealth, ANALYTICS_POLL_MS);
    return () => clearInterval(analyticsTimer);
  }, [loadAnalyticsAndHealth]);

  const isSimRunning =
    simulation?.status === "RUNNING" ||
    simulation?.status === "PAUSED" ||
    simulation?.status === "STARTING";

  useEffect(() => {
    if (activeTab !== "simulation" && !isSimRunning) {
      return undefined;
    }
    const simTimer = setInterval(loadSimulationStatus, SIMULATION_POLL_MS);
    return () => clearInterval(simTimer);
  }, [activeTab, isSimRunning, loadSimulationStatus]);

  const handleStartRace = async ({ name, trackName }) => {
    setActionLoading(true);
    setActionError(null);
    try {
      await startRace({ name, trackName });
      await Promise.all([loadLiveTelemetry(), loadAnalyticsAndHealth()]);
    } catch (err) {
      setActionError(err.message);
    } finally {
      setActionLoading(false);
    }
  };

  const handleFinishRace = async () => {
    setActionLoading(true);
    setActionError(null);
    try {
      await finishRace();
      await Promise.all([loadLiveTelemetry(), loadAnalyticsAndHealth()]);
    } catch (err) {
      setActionError(err.message);
    } finally {
      setActionLoading(false);
    }
  };

  const runSimAction = async (actionFn) => {
    setSimActionLoading(true);
    setSimActionError(null);
    try {
      const res = await actionFn();
      if (res?.simulation) {
        setSimulation(res.simulation);
      } else {
        await loadSimulationStatus();
      }
      await Promise.all([loadLiveTelemetry(), loadAnalyticsAndHealth()]);
    } catch (err) {
      setSimActionError(err.message);
      await loadSimulationStatus();
    } finally {
      setSimActionLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col lg:flex-row">
      <SidebarNav
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        collapsed={sidebarCollapsed}
        onToggleCollapse={() => setSidebarCollapsed((prev) => !prev)}
        mobileOpen={mobileNavOpen}
        onToggleMobile={setMobileNavOpen}
        simulationStatus={simulation?.status}
      />

      <main className="flex-1 min-w-0 px-4 py-5 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-7xl space-y-5">
          <HeaderBar
            backendConnected={backendConnected}
            health={health}
            race={race}
            team={team}
            lastUpdated={lastUpdated}
          />

          {connectionError && (
            <div
              role="alert"
              className="flex items-center gap-2.5 rounded-xl border border-orange-500/40 bg-orange-500/10 px-4 py-3 text-xs text-orange-200"
              data-testid="backend-error-banner"
            >
              <AlertTriangle className="h-4 w-4 shrink-0 text-orange-400" />
              <span>{connectionError}</span>
            </div>
          )}

          {activeTab === "dashboard" && (
            <>
              <RaceControlPanel
                race={race}
                backendConnected={backendConnected}
                actionLoading={actionLoading}
                actionError={actionError}
                onStartRace={handleStartRace}
                onFinishRace={handleFinishRace}
              />

              <LiveTelemetryGrid
                telemetry={latestTelemetry}
                loading={initialLoading}
              />

              <AnalyticsPanel analyticsData={analyticsData} />

              <TelemetryCharts history={telemetryHistory} />

              <TeamCarPanel team={team} car={car} />
            </>
          )}

          {activeTab === "simulation" && (
            <SimulationPage
              simulation={simulation}
              backendConnected={backendConnected}
              actionLoading={simActionLoading}
              actionError={simActionError}
              onStartSimulation={(cfg) => runSimAction(() => startSimulation(cfg))}
              onPauseSimulation={() => runSimAction(() => pauseSimulation())}
              onResumeSimulation={() => runSimAction(() => resumeSimulation())}
              onStopSimulation={() => runSimAction(() => stopSimulation())}
            />
          )}

          {activeTab === "strategy" && (
            <RaceStrategyPage
              strategyData={pitStrategy}
              loading={strategyLoading}
              error={strategyError}
              targetLapsInput={targetLapsInput}
              onChangeTargetLaps={setTargetLapsInput}
            />
          )}
        </div>
      </main>
    </div>
  );
}
