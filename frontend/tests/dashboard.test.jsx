import React from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "../src/App";
import AnalyticsPanel from "../src/components/AnalyticsPanel";
import HeaderBar from "../src/components/HeaderBar";
import LiveTelemetryGrid from "../src/components/LiveTelemetryGrid";
import RaceControlPanel from "../src/components/RaceControlPanel";
import TeamCarPanel from "../src/components/TeamCarPanel";
import TelemetryCharts from "../src/components/TelemetryCharts";

const SAMPLE_TELEMETRY = {
  id: 12,
  race_id: 1,
  speed_kmh: 254.6,
  rpm: 7850,
  gear: 6,
  throttle_percent: 98.5,
  brake_percent: 0.0,
  front_left_tyre_temp: 91.2,
  front_right_tyre_temp: 93.4,
  rear_left_tyre_temp: 88.1,
  rear_right_tyre_temp: 89.7,
  brake_temp: 540.0,
  fuel_litres: 96.45,
  lap_number: 2,
  lap_time_seconds: 134.25,
  recorded_at: "2026-12-13T12:00:00+00:00",
};

describe("Dashboard components", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders HeaderBar with branding, connection, and race status", () => {
    render(
      <HeaderBar
        backendConnected={true}
        health={{ status: "healthy", database: "connected" }}
        race={{ id: 1, status: "active" }}
        team={{ name: "Apex Motorsport", car_id: "APEX-01" }}
      />
    );

    expect(screen.getByText("GT3 RaceOps")).toBeInTheDocument();
    expect(screen.getByText("APEX-01")).toBeInTheDocument();
    expect(screen.getByText("Apex Motorsport")).toBeInTheDocument();
    expect(screen.getByTestId("backend-status-badge")).toHaveTextContent("Connected");
    expect(screen.getByTestId("race-status-badge")).toHaveTextContent("ACTIVE");
  });

  it("enforces valid Start/Finish button states in RaceControlPanel", () => {
    const onStart = vi.fn();
    const onFinish = vi.fn();

    const { rerender } = render(
      <RaceControlPanel
        race={null}
        backendConnected={true}
        actionLoading={false}
        actionError={null}
        onStartRace={onStart}
        onFinishRace={onFinish}
      />
    );

    const startBtn = screen.getByRole("button", { name: /start race/i });
    const finishBtn = screen.getByRole("button", { name: /finish race/i });
    expect(startBtn).toBeEnabled();
    expect(finishBtn).toBeDisabled();

    fireEvent.click(startBtn);
    expect(onStart).toHaveBeenCalledTimes(1);

    rerender(
      <RaceControlPanel
        race={{
          id: 1,
          name: "Spa Test",
          track_name: "Spa",
          car_id: "APEX-01",
          status: "active",
          telemetry_count: 15,
          lap_count: 1,
        }}
        backendConnected={true}
        actionLoading={false}
        actionError="Duplicate race rejected"
        onStartRace={onStart}
        onFinishRace={onFinish}
      />
    );

    expect(screen.getByRole("button", { name: /start race/i })).toBeDisabled();
    expect(screen.getByRole("button", { name: /finish race/i })).toBeEnabled();
    expect(screen.getByRole("alert")).toHaveTextContent("Duplicate race rejected");

    fireEvent.click(screen.getByRole("button", { name: /finish race/i }));
    expect(onFinish).toHaveBeenCalledTimes(1);
  });

  it("renders empty state and live telemetry fields in LiveTelemetryGrid", () => {
    const { rerender } = render(<LiveTelemetryGrid telemetry={null} loading={false} />);
    expect(screen.getByTestId("telemetry-empty-state")).toBeInTheDocument();

    rerender(<LiveTelemetryGrid telemetry={SAMPLE_TELEMETRY} loading={false} />);
    expect(screen.getByText("254.6")).toBeInTheDocument();
    expect(screen.getByText("7850")).toBeInTheDocument();
    expect(screen.getByText("G6")).toBeInTheDocument();
    expect(screen.getByText("96.45")).toBeInTheDocument();
    expect(screen.getByText("93.4")).toBeInTheDocument();
    expect(screen.getByText("540.0")).toBeInTheDocument();
  });

  it("renders AnalyticsPanel empty state and summary metrics", () => {
    const { rerender } = render(<AnalyticsPanel analyticsData={null} />);
    expect(screen.getByTestId("analytics-empty-state")).toBeInTheDocument();

    rerender(
      <AnalyticsPanel
        analyticsData={{
          race_id: 1,
          analytics: {
            sample_count: 10,
            average_speed_kmh: 185.5,
            max_speed_kmh: 281.2,
            average_rpm: 7340.0,
            fuel_consumption: { total_fuel_consumed_litres: 4.5 },
            average_tyre_temperature_c: { overall: 89.2 },
          },
        }}
      />
    );
    expect(screen.getByText("185.50")).toBeInTheDocument();
    expect(screen.getByText("281.20")).toBeInTheDocument();
    expect(screen.getByText("7340")).toBeInTheDocument();
    expect(screen.getByText("4.50")).toBeInTheDocument();
    expect(screen.getByText("89.20")).toBeInTheDocument();
  });

  it("renders full App with mocked backend responses and handles disconnection", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (url) => {
      const target = String(url);
      if (target.includes("/health")) {
        return { ok: true, status: 200, json: async () => ({ status: "healthy", database: "connected" }) };
      }
      if (target.includes("/api/team")) {
        return { ok: true, status: 200, json: async () => ({ name: "Apex Motorsport", car_id: "APEX-01", category: "GT3 Endurance", headquarters: "Silverstone", series: "GT3" }) };
      }
      if (target.includes("/api/car")) {
        return { ok: true, status: 200, json: async () => ({ car_id: "APEX-01", engine: "4.0L Twin-Turbo V8", gearbox: "6-Speed", class: "FIA GT3", dry_weight_kg: 1285, max_rpm: 8500, fuel_capacity_litres: 120, optimal_tyre_temp_c: { min: 75, max: 100 } }) };
      }
      if (target.includes("/api/race/current")) {
        return { ok: true, status: 200, json: async () => ({ active: true, race: { id: 1, name: "Live Mock Race", track_name: "Spa", car_id: "APEX-01", status: "active", telemetry_count: 1, lap_count: 1 } }) };
      }
      if (target.includes("/api/telemetry/latest")) {
        return { ok: true, status: 200, json: async () => ({ race_id: 1, telemetry: SAMPLE_TELEMETRY }) };
      }
      if (target.includes("/api/telemetry/history")) {
        return { ok: true, status: 200, json: async () => ({ items: [SAMPLE_TELEMETRY], pagination: { total: 1 } }) };
      }
      if (target.includes("/api/analytics/summary")) {
        return {
          ok: true,
          status: 200,
          json: async () => ({
            race_id: 1,
            analytics: {
              sample_count: 1,
              average_speed_kmh: 254.6,
              max_speed_kmh: 254.6,
              average_rpm: 7850,
              fuel_consumption: { total_fuel_consumed_litres: 0.0 },
              average_tyre_temperature_c: { overall: 90.6 },
            },
          }),
        };
      }
      return { ok: false, status: 404, json: async () => ({ error: "Not found" }) };
    });

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("Live Mock Race")).toBeInTheDocument();
      expect(screen.getByText("4.0L Twin-Turbo V8")).toBeInTheDocument();
      expect(screen.getByTestId("backend-status-badge")).toHaveTextContent("Connected");
    });

    // Simulate backend disconnection on subsequent failure
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new Error("Connection refused"));
    const finishBtn = screen.getByRole("button", { name: /finish race/i });
    fireEvent.click(finishBtn);

    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent("Cannot reach GT3 RaceOps backend");
    });
  });

  it("handles loading state, start-to-finish transition, and missing/invalid telemetry values safely", async () => {
    // Loading state in LiveTelemetryGrid
    const { rerender } = render(<LiveTelemetryGrid telemetry={null} loading={true} />);
    expect(screen.getByText(/connecting to apex-01 telemetry stream/i)).toBeInTheDocument();

    // Missing / invalid / NaN values render safely without "NaN" or "Gundefined"
    rerender(
      <LiveTelemetryGrid
        loading={false}
        telemetry={{
          id: 99,
          speed_kmh: "not-a-number",
          rpm: null,
          gear: undefined,
          throttle_percent: "invalid",
          brake_percent: null,
          front_left_tyre_temp: NaN,
          front_right_tyre_temp: undefined,
          rear_left_tyre_temp: null,
          rear_right_tyre_temp: "bad",
          brake_temp: undefined,
          fuel_litres: null,
          lap_number: null,
          lap_time_seconds: "bad",
        }}
      />
    );
    expect(screen.queryByText(/NaN/)).not.toBeInTheDocument();
    expect(screen.queryByText(/Gundefined/)).not.toBeInTheDocument();
    expect(screen.getAllByText("—").length).toBeGreaterThanOrEqual(8);

    // AnalyticsPanel handles invalid numeric values safely
    render(
      <AnalyticsPanel
        analyticsData={{
          race_id: 2,
          analytics: {
            sample_count: 3,
            average_speed_kmh: "invalid",
            max_speed_kmh: null,
            average_rpm: undefined,
            fuel_consumption: {},
            average_tyre_temperature_c: {},
          },
        }}
      />
    );
    expect(screen.queryByText(/NaN/)).not.toBeInTheDocument();

    // TelemetryCharts empty vs populated and TeamCarPanel missing metadata
    const { rerender: rerenderCharts } = render(<TelemetryCharts history={[]} />);
    expect(screen.getByTestId("charts-empty-state")).toBeInTheDocument();
    rerenderCharts(<TelemetryCharts history={[SAMPLE_TELEMETRY]} />);
    expect(screen.getByText(/showing 1 recent sample$/i)).toBeInTheDocument();

    render(<TeamCarPanel team={null} car={null} />);
    expect(screen.getByText(/team metadata unavailable/i)).toBeInTheDocument();
    expect(screen.getByText(/vehicle specifications unavailable/i)).toBeInTheDocument();
  });

  it("supports Start Race and Finish Race lifecycle through App API calls", async () => {
    let activeRace = null;
    vi.spyOn(globalThis, "fetch").mockImplementation(async (url, opts) => {
      const target = String(url);
      if (target.includes("/health")) {
        return { ok: true, status: 200, json: async () => ({ status: "healthy", database: "connected" }) };
      }
      if (target.includes("/api/team")) {
        return { ok: true, status: 200, json: async () => ({ name: "Apex Motorsport", car_id: "APEX-01" }) };
      }
      if (target.includes("/api/car")) {
        return { ok: true, status: 200, json: async () => ({ car_id: "APEX-01" }) };
      }
      if (target.includes("/api/race/start") && opts?.method === "POST") {
        activeRace = { id: 7, name: "TDD Sprint Race", track_name: "Spa", car_id: "APEX-01", status: "active", telemetry_count: 0, lap_count: 0 };
        return { ok: true, status: 201, json: async () => ({ message: "Race started.", race: activeRace }) };
      }
      if (target.includes("/api/race/finish") && opts?.method === "POST") {
        activeRace = null;
        return { ok: true, status: 200, json: async () => ({ message: "Race finished." }) };
      }
      if (target.includes("/api/race/current")) {
        return activeRace
          ? { ok: true, status: 200, json: async () => ({ active: true, race: activeRace }) }
          : { ok: false, status: 404, json: async () => ({ active: false }) };
      }
      if (target.includes("/api/telemetry/history")) {
        return { ok: true, status: 200, json: async () => ({ items: [], pagination: { total: 0 } }) };
      }
      return { ok: false, status: 404, json: async () => ({ error: "Not found" }) };
    });

    render(<App />);
    await waitFor(() => {
      expect(screen.getByTestId("race-status-badge")).toHaveTextContent("IDLE");
    });

    fireEvent.click(screen.getByRole("button", { name: /start race/i }));
    await waitFor(() => {
      expect(screen.getByTestId("race-status-badge")).toHaveTextContent("ACTIVE");
      expect(screen.getByText("TDD Sprint Race")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /finish race/i }));
    await waitFor(() => {
      expect(screen.getByTestId("race-status-badge")).toHaveTextContent("IDLE");
    });
  });
});
