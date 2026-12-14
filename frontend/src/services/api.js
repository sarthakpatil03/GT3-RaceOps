const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(message, status = null, details = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.details = details;
  }
}

async function requestJson(path, options = {}) {
  const url = `${API_BASE_URL}${path}`;
  const headers = {
    Accept: "application/json",
    ...(options.body ? { "Content-Type": "application/json" } : {}),
    ...(options.headers || {}),
  };

  let response;
  try {
    response = await fetch(url, { ...options, headers });
  } catch (err) {
    throw new ApiError(
      `Cannot reach GT3 RaceOps backend (${err?.message || "network error"})`,
      null
    );
  }

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    const message = data?.error || `Request failed with HTTP ${response.status}`;
    throw new ApiError(message, response.status, data?.details || null);
  }

  return data;
}

export async function fetchHealth() {
  return requestJson("/health");
}

export async function fetchTeam() {
  return requestJson("/api/team");
}

export async function fetchCar() {
  return requestJson("/api/car");
}

export async function fetchCurrentRace() {
  try {
    const data = await requestJson("/api/race/current");
    return { active: Boolean(data?.active), race: data?.race || null };
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) {
      return { active: false, race: null };
    }
    throw err;
  }
}

export async function startRace({ name, trackName } = {}) {
  const payload = {};
  if (name && name.trim()) {
    payload.name = name.trim();
  }
  if (trackName && trackName.trim()) {
    payload.track_name = trackName.trim();
  }
  return requestJson("/api/race/start", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function finishRace() {
  return requestJson("/api/race/finish", {
    method: "POST",
    body: JSON.stringify({}),
  });
}

export async function fetchLatestTelemetry(raceId = null) {
  const query = raceId ? `?race_id=${encodeURIComponent(raceId)}` : "";
  try {
    const data = await requestJson(`/api/telemetry/latest${query}`);
    return data?.telemetry || null;
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) {
      return null;
    }
    throw err;
  }
}

export async function fetchTelemetryHistory({ page = 1, perPage = 60, raceId = null } = {}) {
  const params = new URLSearchParams({
    page: String(page),
    per_page: String(perPage),
  });
  if (raceId) {
    params.set("race_id", String(raceId));
  }
  return requestJson(`/api/telemetry/history?${params.toString()}`);
}

export async function fetchAnalyticsSummary(raceId = null) {
  const query = raceId ? `?race_id=${encodeURIComponent(raceId)}` : "";
  try {
    return await requestJson(`/api/analytics/summary${query}`);
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) {
      return null;
    }
    throw err;
  }
}

export async function fetchSimulationStatus() {
  return requestJson("/api/simulation/status");
}

export async function startSimulation({
  raceName,
  laps,
  speed,
  incident,
  finishRace = true,
} = {}) {
  return requestJson("/api/simulation/start", {
    method: "POST",
    body: JSON.stringify({
      race_name: raceName,
      laps: Number(laps),
      speed: Number(speed),
      incident,
      finish_race: Boolean(finishRace),
    }),
  });
}

export async function pauseSimulation() {
  return requestJson("/api/simulation/pause", {
    method: "POST",
    body: JSON.stringify({}),
  });
}

export async function resumeSimulation() {
  return requestJson("/api/simulation/resume", {
    method: "POST",
    body: JSON.stringify({}),
  });
}

export async function stopSimulation() {
  return requestJson("/api/simulation/stop", {
    method: "POST",
    body: JSON.stringify({}),
  });
}

export async function fetchPitStrategy({ raceId = null, targetLaps = null } = {}) {
  const params = new URLSearchParams();
  if (raceId) {
    params.set("race_id", String(raceId));
  }
  if (targetLaps) {
    params.set("target_laps", String(targetLaps));
  }
  const qs = params.toString();
  return requestJson(`/api/strategy/pit${qs ? `?${qs}` : ""}`);
}

export async function fetchPitStrategyHistory({ raceId = null, limit = 20 } = {}) {
  const params = new URLSearchParams({ limit: String(limit) });
  if (raceId) {
    params.set("race_id", String(raceId));
  }
  return requestJson(`/api/strategy/history?${params.toString()}`);
}
