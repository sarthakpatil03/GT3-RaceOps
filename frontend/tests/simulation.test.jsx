import React from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "../src/App";
import SimulationPage from "../src/components/SimulationPage";

function buildMockFetch({ simStatus = "IDLE", startFail = null } = {}) {
  let currentSim = {
    status: simStatus,
    running: simStatus === "RUNNING" || simStatus === "PAUSED",
    pid: simStatus === "RUNNING" || simStatus === "PAUSED" ? 1234 : null,
    config:
      simStatus === "IDLE"
        ? null
        : {
            race_name: "Spa 3-Lap Normal Race",
            laps: 3,
            speed: 15,
            incident: "NORMAL_RACE",
            finish_race: true,
          },
    supported_controls: {
      start: simStatus !== "RUNNING" && simStatus !== "PAUSED",
      pause: simStatus === "RUNNING",
      resume: simStatus === "PAUSED",
      stop: simStatus === "RUNNING" || simStatus === "PAUSED",
    },
    metrics: {
      current_lap: simStatus === "IDLE" ? null : 2,
      completed_laps: simStatus === "COMPLETED" ? 3 : 1,
      telemetry_samples: simStatus === "IDLE" ? 0 : 185,
      sent_count: simStatus === "IDLE" ? 0 : 185,
      failed_count: 0,
    },
    logs:
      simStatus === "IDLE"
        ? []
        : ["[API] Connected to race #1", "[LAP 1] Completed in 146.0s"],
    error: null,
    last_result: null,
  };

  return vi.spyOn(globalThis, "fetch").mockImplementation(async (url, opts) => {
    const target = String(url);
    if (target.includes("/health")) {
      return { ok: true, status: 200, json: async () => ({ status: "healthy", database: "connected" }) };
    }
    if (target.includes("/api/team")) {
      return { ok: true, status: 200, json: async () => ({ name: "Apex Motorsport", car_id: "APEX-01" }) };
    }
    if (target.includes("/api/car")) {
      return { ok: true, status: 200, json: async () => ({ car_id: "APEX-01", engine: "4.0L V8" }) };
    }
    if (target.includes("/api/race/current")) {
      return { ok: false, status: 404, json: async () => ({ active: false }) };
    }
    if (target.includes("/api/telemetry/history")) {
      return { ok: true, status: 200, json: async () => ({ items: [], pagination: { total: 0 } }) };
    }
    if (target.includes("/api/simulation/status")) {
      return { ok: true, status: 200, json: async () => currentSim };
    }
    if (target.includes("/api/strategy/pit")) {
      return {
        ok: true,
        status: 200,
        json: async () => ({
          race_condition: "NO_RACE",
          telemetry_freshness: { status: "NO_DATA" },
          progress: { completed_laps: 0, remaining_distance_known: false },
          recommendation: { decision: "STAY OUT", urgency: "NONE", priority: "P4", reasons: ["Insufficient data."] },
          fuel_strategy: { status: "INSUFFICIENT_DATA", note: "Insufficient data." },
          tyre_strategy: { status: "INSUFFICIENT_DATA", summary: "Insufficient data." },
          brake_strategy: { status: "INSUFFICIENT_DATA", summary: "Insufficient data." },
          history: [],
        }),
      };
    }
    if (target.includes("/api/simulation/start") && opts?.method === "POST") {
      if (startFail) {
        return { ok: false, status: startFail.status, json: async () => ({ error: startFail.message }) };
      }
      const body = JSON.parse(opts.body);
      currentSim = {
        ...currentSim,
        status: "RUNNING",
        running: true,
        pid: 8899,
        config: body,
        supported_controls: { start: false, pause: true, resume: false, stop: true },
        logs: ["[SIM] Started APEX-01"],
      };
      return { ok: true, status: 202, json: async () => ({ message: "Simulation started.", simulation: currentSim }) };
    }
    if (target.includes("/api/simulation/pause") && opts?.method === "POST") {
      currentSim = {
        ...currentSim,
        status: "PAUSED",
        supported_controls: { start: false, pause: false, resume: true, stop: true },
        logs: [...currentSim.logs, "[SIM] Paused."],
      };
      return { ok: true, status: 200, json: async () => ({ simulation: currentSim }) };
    }
    if (target.includes("/api/simulation/resume") && opts?.method === "POST") {
      currentSim = {
        ...currentSim,
        status: "RUNNING",
        supported_controls: { start: false, pause: true, resume: false, stop: true },
        logs: [...currentSim.logs, "[SIM] Resumed."],
      };
      return { ok: true, status: 200, json: async () => ({ simulation: currentSim }) };
    }
    if (target.includes("/api/simulation/stop") && opts?.method === "POST") {
      currentSim = {
        ...currentSim,
        status: "STOPPED",
        running: false,
        pid: null,
        supported_controls: { start: true, pause: false, resume: false, stop: false },
        logs: [...currentSim.logs, "[SIM] Stopping simulator..."],
      };
      return { ok: true, status: 200, json: async () => ({ simulation: currentSim }) };
    }
    return { ok: false, status: 404, json: async () => ({ error: "Not found" }) };
  });
}

describe("Sidebar & Simulation Control Center", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("navigates across Dashboard, Simulation, and Race Strategy and collapses sidebar", async () => {
    buildMockFetch();
    render(<App />);

    await waitFor(() => {
      expect(screen.getByTestId("nav-dashboard")).toHaveAttribute("aria-current", "page");
    });

    // Collapse and expand sidebar
    const sidebar = screen.getByTestId("left-sidebar");
    expect(sidebar.className).toContain("w-60");
    fireEvent.click(screen.getByTestId("sidebar-collapse-btn"));
    expect(sidebar.className).toContain("w-[72px]");

    // Navigate to Simulation page
    fireEvent.click(screen.getByTestId("nav-simulation"));
    expect(screen.getByTestId("simulation-page")).toBeInTheDocument();
    expect(screen.getByTestId("nav-simulation")).toHaveAttribute("aria-current", "page");

    // Navigate to Race Strategy page
    fireEvent.click(screen.getByTestId("nav-strategy"));
    await waitFor(() => {
      expect(screen.getByTestId("race-strategy-page")).toBeInTheDocument();
    });
  });

  it("supports preset quick-launch, start, pause, resume, and stop controls via backend API", async () => {
    buildMockFetch();
    render(<App />);

    fireEvent.click(screen.getByTestId("nav-simulation"));
    await waitFor(() => {
      expect(screen.getByTestId("simulation-status-badge")).toHaveTextContent("Status: IDLE");
    });

    // Apply Tyre Overheating quick-launch preset and verify form updates
    fireEvent.click(screen.getByTestId("preset-TYRE_OVERHEATING"));
    expect(screen.getByLabelText(/incident \/ scenario/i)).toHaveValue("TYRE_OVERHEATING");
    expect(screen.getByLabelText(/race name/i)).toHaveValue("Tyre Overheating Incident Demo");

    // Start Simulation
    fireEvent.click(screen.getByTestId("sim-start-btn"));
    await waitFor(() => {
      expect(screen.getByTestId("simulation-status-badge")).toHaveTextContent("Status: RUNNING");
    });
    expect(screen.getByTestId("sim-start-btn")).toBeDisabled();
    expect(screen.getByTestId("sim-pause-btn")).toBeEnabled();
    expect(screen.getByTestId("sim-stop-btn")).toBeEnabled();

    // Pause -> Resume -> Stop
    fireEvent.click(screen.getByTestId("sim-pause-btn"));
    await waitFor(() => {
      expect(screen.getByTestId("simulation-status-badge")).toHaveTextContent("Status: PAUSED");
      expect(screen.getByTestId("sim-resume-btn")).toBeEnabled();
    });

    fireEvent.click(screen.getByTestId("sim-resume-btn"));
    await waitFor(() => {
      expect(screen.getByTestId("simulation-status-badge")).toHaveTextContent("Status: RUNNING");
    });

    fireEvent.click(screen.getByTestId("sim-stop-btn"));
    await waitFor(() => {
      expect(screen.getByTestId("simulation-status-badge")).toHaveTextContent("Status: STOPPED");
      expect(screen.getByTestId("sim-start-btn")).toBeEnabled();
    });
  });

  it("displays API conflict errors and validates form inputs before calling backend", async () => {
    const fetchSpy = buildMockFetch({
      startFail: { status: 409, message: "A simulation process is already running." },
    });
    render(<App />);
    fireEvent.click(screen.getByTestId("nav-simulation"));

    await waitFor(() => {
      expect(screen.getByTestId("sim-start-btn")).toBeEnabled();
    });

    // Client-side validation prevents invalid race name submission
    fireEvent.change(screen.getByLabelText(/race name/i), { target: { value: "   " } });
    fireEvent.click(screen.getByTestId("sim-start-btn"));
    expect(screen.getByTestId("simulation-error-alert")).toHaveTextContent("Race name is required.");
    expect(fetchSpy).not.toHaveBeenCalledWith(
      expect.stringContaining("/api/simulation/start"),
      expect.anything()
    );

    // Reset form restores defaults and submits to backend 409 error
    fireEvent.click(screen.getByTestId("sim-reset-btn"));
    expect(screen.getByLabelText(/race name/i)).toHaveValue("Apex GT3 Endurance Simulation");
    fireEvent.click(screen.getByTestId("sim-start-btn"));

    await waitFor(() => {
      expect(screen.getByTestId("simulation-error-alert")).toHaveTextContent(
        "A simulation process is already running."
      );
    });
  });

  it("renders SimulationPage failed state, logs, and last result accurately", () => {
    render(
      <SimulationPage
        backendConnected={true}
        actionLoading={false}
        actionError={null}
        simulation={{
          status: "FAILED",
          running: false,
          pid: null,
          config: {
            race_name: "Failed Test",
            laps: 2,
            speed: 15,
            incident: "LOW_FUEL",
          },
          supported_controls: { start: true, pause: false, resume: false, stop: false },
          metrics: { current_lap: 1, completed_laps: 0, telemetry_samples: 12, sent_count: 12, failed_count: 1 },
          logs: ["[ERROR] Backend unreachable"],
          error: "Simulation exited abnormally (code 1)",
          last_result: { controller_state: "STOPPED", completed_laps: 0, sent_count: 12, exit_code: 1 },
        }}
        onStartSimulation={vi.fn()}
        onPauseSimulation={vi.fn()}
        onResumeSimulation={vi.fn()}
        onStopSimulation={vi.fn()}
      />
    );

    expect(screen.getByTestId("simulation-status-badge")).toHaveTextContent("Status: FAILED");
    expect(screen.getByTestId("simulation-error-alert")).toHaveTextContent("Simulation exited abnormally");
    expect(screen.getByTestId("simulation-logs")).toHaveTextContent("[ERROR] Backend unreachable");
    expect(screen.getByTestId("last-simulation-result")).toHaveTextContent("Exit Code: 1");
  });
});
