import React from "react";
import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import RaceStrategyPage from "../src/components/RaceStrategyPage";

function makeStrategyPayload(overrides = {}) {
  return {
    race_id: 1,
    race_condition: "ACTIVE",
    telemetry_freshness: { status: "FRESH", age_seconds: 1.1 },
    progress: {
      current_lap: 2,
      completed_laps: 1,
      target_total_laps: 3,
      remaining_laps: 2,
      remaining_distance_known: true,
    },
    recommendation: {
      decision: "STAY OUT",
      urgency: "NONE",
      priority: "P4",
      is_advisory_only: true,
      auto_pit_executed: false,
      reasons: ["All systems nominal on Lap 2: fuel 95.00 L, hottest tyre front_right at 91.0 °C."],
      suggested_next_action: "Stay out; maintain current stint plan.",
      services: {
        tyre_service: "No tyre change required; wear not measured.",
        fuel_service: "Fuel load sufficient (95.00 L remaining).",
        brake_inspection: "No brake inspection required.",
      },
      observed_values: {
        fuel_litres: 95.0,
        brake_temp_c: 500.0,
        hottest_tyre: { position: "front_right", temp_c: 91.0 },
        speed_kmh: 230.0,
        lap_number: 2,
      },
    },
    fuel_strategy: {
      status: "ESTIMATED",
      avg_fuel_per_lap_litres: 2.75,
      estimated_laps_remaining: 34.55,
      conservation_recommended: false,
      note: "Estimated from 1 completed lap(s) at 2.75 L/lap.",
    },
    tyre_strategy: {
      status: "NORMAL",
      hottest_tyre: { position: "front_right", temp_c: 91.0 },
      temps_c: { front_left: 89.0, front_right: 91.0, rear_left: 87.0, rear_right: 88.0 },
      wear_measured: false,
      summary: "Tyre temperatures nominal. Tyre wear is not measured.",
    },
    brake_strategy: {
      status: "NORMAL",
      brake_temp_c: 500.0,
      summary: "Brake temperature nominal at 500.0 °C.",
    },
    history: [
      {
        id: 1,
        lap_number: 2,
        decision: "STAY OUT",
        urgency: "NONE",
        fuel_litres: 95.0,
        hottest_tyre_temp: 91.0,
        brake_temp_c: 500.0,
        reason_summary: "All systems nominal on Lap 2.",
      },
    ],
    ...overrides,
  };
}

describe("RaceStrategyPage", () => {
  it("renders advisory notice, fuel endurance, pit decision, and history", () => {
    render(
      <RaceStrategyPage
        strategyData={makeStrategyPayload()}
        loading={false}
        error={null}
        targetLapsInput=""
        onChangeTargetLaps={vi.fn()}
      />
    );

    expect(screen.getByTestId("advisory-only-badge")).toHaveTextContent("No Auto-Pit Executed");
    expect(screen.getByTestId("pit-decision-badge")).toHaveTextContent("STAY OUT");
    expect(screen.getByTestId("fuel-endurance-value")).toHaveTextContent("~34.55 laps");
    expect(screen.getByTestId("remaining-distance-value")).toHaveTextContent("2 laps");
    expect(screen.getByTestId("strategy-history-table")).toHaveTextContent("All systems nominal on Lap 2.");
  });

  it("renders Insufficient data honestly when lap or distance data is missing", () => {
    render(
      <RaceStrategyPage
        strategyData={makeStrategyPayload({
          race_condition: "NO_RACE",
          progress: {
            current_lap: null,
            completed_laps: 0,
            target_total_laps: null,
            remaining_laps: null,
            remaining_distance_known: false,
          },
          fuel_strategy: {
            status: "INSUFFICIENT_DATA",
            avg_fuel_per_lap_litres: null,
            estimated_laps_remaining: null,
            conservation_recommended: false,
            note: "Insufficient data: need at least 1 completed lap.",
          },
          history: [],
        })}
        loading={false}
        error={null}
        targetLapsInput=""
        onChangeTargetLaps={vi.fn()}
      />
    );

    expect(screen.getByTestId("fuel-endurance-value")).toHaveTextContent("Insufficient data");
    expect(screen.getByTestId("remaining-distance-value")).toHaveTextContent("Insufficient data");
    expect(screen.getByTestId("strategy-history-empty")).toBeInTheDocument();
  });

  it("renders PIT RECOMMENDED state with observed reasons and fuel conservation notice", () => {
    render(
      <RaceStrategyPage
        strategyData={makeStrategyPayload({
          recommendation: {
            decision: "PIT RECOMMENDED",
            urgency: "CRITICAL",
            priority: "P1",
            is_advisory_only: true,
            auto_pit_executed: false,
            reasons: ["Critical fuel reserve: 6.20 L remaining (< 8.0 L)."],
            suggested_next_action: "Call APEX-01 into pit lane.",
            services: {
              tyre_service: "Simulated tyre change recommended.",
              fuel_service: "Refuel recommended at stop.",
              brake_inspection: "Brake inspection recommended.",
            },
            observed_values: {
              fuel_litres: 6.2,
              brake_temp_c: 810.0,
              hottest_tyre: { position: "front_right", temp_c: 113.0 },
              speed_kmh: 190.0,
              lap_number: 4,
            },
          },
          fuel_strategy: {
            status: "ESTIMATED",
            avg_fuel_per_lap_litres: 2.8,
            estimated_laps_remaining: 2.21,
            conservation_recommended: true,
            note: "Fuel reserve critical.",
          },
        })}
        loading={false}
        error={null}
        targetLapsInput=""
        onChangeTargetLaps={vi.fn()}
      />
    );

    expect(screen.getByTestId("pit-decision-badge")).toHaveTextContent("PIT RECOMMENDED");
    expect(screen.getByTestId("pit-reasons-list")).toHaveTextContent("6.20 L remaining");
    expect(screen.getByText(/fuel conservation recommended/i)).toBeInTheDocument();
  });
});
