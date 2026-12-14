# System Architecture — GT3 RaceOps

This document describes the **actual implemented architecture** of GT3 RaceOps and clearly distinguishes **locally verified runtime components** from **configured (not locally executed) deployment and monitoring infrastructure**.

---

## 1. Architecture Diagram

```mermaid
flowchart LR
    subgraph LocalVerified["Locally Implemented & Verified (Windows 11, Python 3.9.11, Node 24)"]
        SIM["APEX-01 Telemetry Simulator<br/>(simulator/, Python 3.9 stdlib)"]
        UI["React 18 Race Dashboard<br/>(frontend/, Vite + Tailwind + Recharts)"]
        API["Flask REST API & Observability<br/>(backend/app/, /health, /metrics, JSON Logs)"]
        AN["Pandas & NumPy Analytics<br/>(analytics_service.py)"]
        DB[("SQLite Database<br/>(backend/instance/raceops.db)")]

        SIM -- "POST /api/race/start, /api/telemetry" --> API
        UI -- "HTTP Polling via Vite Proxy (/api, /health)" --> API
        API --> AN
        API <--> DB
    end

    subgraph ConfiguredInfra["Configured Infrastructure (YAML/JSON Validated, Not Executed Locally)"]
        NGINX["Nginx Reverse Proxy & SPA<br/>(frontend.Dockerfile)"]
        PROM["Prometheus Scraper<br/>(monitoring/prometheus/prometheus.yml)"]
        GRAF["Grafana Dashboard<br/>(monitoring/grafana/, 6 PromQL Panels)"]
        K8S["Kubernetes Manifests<br/>(infra/k8s/: ConfigMap, PVC, Deployments, Services)"]
        GHA["GitHub Actions CI/CD<br/>(.github/workflows/ci.yml & docker.yml)"]

        NGINX -. "Proxy /api & /health" .-> API
        PROM -. "Scrape /metrics every 5s" .-> API
        GRAF -. "PromQL Queries" .-> PROM
        K8S -. "Single-Replica Pod + PVC" .-> API
        GHA -. "Runs Pytest, Vitest, Bandit, pip-audit, Docker Build" .-> LocalVerified
    end
```

---

## 2. Core Components (Locally Verified)

1. **GT3 Telemetry Simulator (`simulator/`):**
   - `track.py`: 7,000 m Spa-inspired circuit with `STRAIGHT`, `BRAKING_ZONE`, `SLOW_CORNER`, `MEDIUM_CORNER`, and `FAST_CORNER` segments.
   - `vehicle.py`: Simulates speed, 6-speed gearbox & RPM coupling, throttle/brake pedals, 4-wheel tyre temps, brake temp, fuel burn, lap timing, and 5 incident scenarios (`NORMAL_RACE`, `TYRE_OVERHEATING`, `BRAKE_OVERHEATING`, `LOW_FUEL`, `PERFORMANCE_DEGRADATION`).
   - `client.py`: Standard-library `http.client` JSON client enforcing `http://`/`https://` URLs and tracking every failed request.
   - `cli.py`: Supports CLI flags (`--laps`, `--speed`, `--incident`, `--finish-race`) and live interactive commands (`start`, `pause`, `resume`, `stop`, `status`, `incident`, `speed`, `laps`).

2. **Flask Backend & Analytics (`backend/app/`):**
   - **Models (`models/`):** `Race` (`races`), `Telemetry` (`telemetry`), and `Lap` (`laps` with `uq_race_lap_number`).
   - **Routes (`routes/`):**
     - `GET /health` (app + DB readiness) and `GET /health/live` (process liveness)
     - `GET /metrics` (Prometheus metrics)
     - `GET /api/team`, `GET /api/car`
     - `POST /api/race/start`, `GET /api/race/current`, `POST /api/race/finish`
     - `POST /api/telemetry`, `GET /api/telemetry/latest`, `GET /api/telemetry/history`
     - `GET /api/analytics/summary`
   - **Analytics (`services/analytics_service.py`):** Uses Pandas DataFrames and NumPy arrays for mean/max speed, mean RPM, fuel burn (ignoring refuel increases), and tyre temperature averages.
   - **Observability (`logging_config.py`, `extensions.py`):** Emits single-line JSON logs and exposes `raceops_http_requests_total`, `raceops_http_request_duration_seconds`, `raceops_telemetry_records_ingested_total`, and `raceops_active_races`.

3. **React Dashboard (`frontend/`):**
   - Polls `/api/race/current`, `/api/telemetry/latest`, `/api/telemetry/history` (1.5s) and `/health`, `/api/analytics/summary` (3s) via Vite's dev proxy (`/api` and `/health` -> `http://127.0.0.1:5000`).
   - Modular components in `frontend/src/components/`: `HeaderBar`, `RaceControlPanel`, `LiveTelemetryGrid`, `TelemetryCharts`, `AnalyticsPanel`, and `TeamCarPanel`.

---

## 3. Configured Deployment & Monitoring Infrastructure

- **Docker & Compose (`infra/docker/`, `docker-compose.yml`):** Multi-stage Python `3.9-slim` backend and Node `24-alpine` -> Nginx `1.27-alpine` frontend alongside Prometheus and Grafana on `raceops-net` with persistent volumes (`raceops_sqlite_data`, `prometheus_data`, `grafana_data`).
- **Kubernetes (`infra/k8s/`):** Single-replica backend (`strategy: Recreate` + `ReadWriteOnce` PVC for SQLite), `ClusterIP` services, `ConfigMap`, HTTP probes, and resource limits. Production horizontal scaling requires migrating `DATABASE_URL` to PostgreSQL.
- **CI/CD (`.github/workflows/`):** Automated Pytest (Python `3.9` & `3.11`), Vitest + Vite build (Node `24`), Bandit, `pip-audit`, and Docker build validation (`push: false`).
