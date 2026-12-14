import { afterEach, describe, expect, it, vi } from "vitest";
import {
  ApiError,
  fetchCurrentRace,
  fetchLatestTelemetry,
  fetchPitStrategy,
  fetchPitStrategyHistory,
  fetchSimulationStatus,
  pauseSimulation,
  resumeSimulation,
  startRace,
  startSimulation,
  stopSimulation,
} from "../src/services/api";

describe("API service", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("returns inactive race cleanly when GET /api/race/current returns 404", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce({
      ok: false,
      status: 404,
      json: async () => ({ active: false, error: "No active race session found." }),
    });

    const result = await fetchCurrentRace();
    expect(result).toEqual({ active: false, race: null });
  });

  it("returns null cleanly when GET /api/telemetry/latest returns 404", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce({
      ok: false,
      status: 404,
      json: async () => ({ error: "No telemetry records found for this race." }),
    });

    const result = await fetchLatestTelemetry();
    expect(result).toBeNull();
  });

  it("throws ApiError with HTTP status on 409 conflict during startRace", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce({
      ok: false,
      status: 409,
      json: async () => ({ error: "An active race session is already running." }),
    });

    await expect(startRace({ name: "Spa" })).rejects.toMatchObject({
      name: "ApiError",
      status: 409,
      message: "An active race session is already running.",
    });
  });

  it("throws ApiError when network request fails", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValueOnce(new Error("ECONNREFUSED"));

    await expect(fetchCurrentRace()).rejects.toBeInstanceOf(ApiError);
  });

  it("calls simulation control endpoints and surfaces HTTP errors", async () => {
    const fetchSpy = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValueOnce({ ok: true, status: 200, json: async () => ({ status: "IDLE" }) })
      .mockResolvedValueOnce({ ok: true, status: 202, json: async () => ({ simulation: { status: "RUNNING" } }) })
      .mockResolvedValueOnce({ ok: true, status: 200, json: async () => ({ simulation: { status: "PAUSED" } }) })
      .mockResolvedValueOnce({ ok: true, status: 200, json: async () => ({ simulation: { status: "RUNNING" } }) })
      .mockResolvedValueOnce({ ok: false, status: 409, json: async () => ({ error: "No active simulation to stop." }) });

    await expect(fetchSimulationStatus()).resolves.toEqual({ status: "IDLE" });
    await startSimulation({ raceName: "Test", laps: 2, speed: 10, incident: "LOW_FUEL" });
    await pauseSimulation();
    await resumeSimulation();
    await expect(stopSimulation()).rejects.toMatchObject({ status: 409 });

    expect(fetchSpy).toHaveBeenCalledTimes(5);
  });

  it("fetches pit strategy and recommendation history with optional query params", async () => {
    const fetchSpy = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValueOnce({ ok: true, status: 200, json: async () => ({ recommendation: { decision: "STAY OUT" } }) })
      .mockResolvedValueOnce({ ok: true, status: 200, json: async () => ({ history: [] }) });

    await expect(fetchPitStrategy({ raceId: 2, targetLaps: 5 })).resolves.toEqual({
      recommendation: { decision: "STAY OUT" },
    });
    await expect(fetchPitStrategyHistory({ raceId: 2, limit: 10 })).resolves.toEqual({ history: [] });
    expect(fetchSpy).toHaveBeenNthCalledWith(
      1,
      "/api/strategy/pit?race_id=2&target_laps=5",
      expect.any(Object)
    );
    expect(fetchSpy).toHaveBeenNthCalledWith(
      2,
      "/api/strategy/history?limit=10&race_id=2",
      expect.any(Object)
    );
  });
});
