# System Architecture — GT3 RaceOps

**Document Status:** Phase 1 Baseline (Planned Architecture)  
**Runtime Baseline:** Python `3.9.11` | Node.js `v24.11.0` | Windows 11 & Linux Containers

---

## 1. Architectural Overview

GT3 RaceOps uses a clean, pragmatic **3-tier modular architecture** tailored for a one-day build and reliable local or containerized execution:

1. **Telemetry Simulator (`simulator/`)**: A standalone Python process simulating car `APEX-01` across an endurance race and streaming JSON telemetry packets over HTTP.
2. **Backend API & Analytics Engine (`backend/`)**: A Flask application serving REST endpoints, JWT authentication, SQLite/PostgreSQL persistence, Pandas/NumPy telemetry & pit-strategy analytics, alert evaluation, structured logs, and Prometheus metrics.
3. **Race Engineering Dashboard (`frontend/`)**: A React + Vite + Tailwind CSS + Recharts single-page application polling the backend API to visualize live telemetry, alerts, lap history, and pit-stop strategy.
4. **DevOps & Observability Layer (`infra/`, `monitoring/`, `.github/workflows/`)**: Dockerfiles, Docker Compose stack (with PostgreSQL, Prometheus, and Grafana), Kubernetes manifests, and GitHub Actions CI/CD + DevSecOps checks.

---

## 2. High-Level Component Diagram

```text
+--------------------------+        HTTP POST /api/telemetry        +----------------------------------------+
|   Telemetry Simulator    | -------------------------------------> |          Flask Backend API             |
| (simulator/, Python 3.9) |     (JSON packets for APEX-01)         |         (backend/app/, Python 3.9)     |
+--------------------------+                                        |                                        |
                                                                    |  - Auth (JWT)                          |
+--------------------------+      HTTP GET / POST (JSON + JWT)      |  - Telemetry Ingestion & Alert Rules   |
|  React Race Dashboard    | <------------------------------------> |  - Analytics (Pandas & NumPy)          |
| (frontend/, Vite/Recharts)|                                       |  - Health (/health) & Metrics (/metrics)|
+--------------------------+                                        +-------------------+--------------------+
                                                                                        |
                                                                          SQLAlchemy / DB Driver
                                                                          (DATABASE_URL switch)
                                                                                        |
                                                                    +-------------------v--------------------+
                                                                    |               Database                 |
                                                                    |  Local Dev: SQLite (.db file)          |
                                                                    |  Docker/Prod: PostgreSQL               |
                                                                    +----------------------------------------+

+------------------------------------------------------------------------------------------------------------+
|                              Monitoring, Security & DevOps Infrastructure                                  |
|  - Prometheus scrapes Flask /metrics  --->  Grafana visualizes API latency, telemetry rate & car KPIs      |
|  - GitHub Actions runs Pytest, Vitest, Bandit, pip-audit, and Docker image build validation                |
|  - Docker Compose runs local multi-container stack; Kubernetes manifests define Deployment/Service/Config  |
+------------------------------------------------------------------------------------------------------------+
```

---

## 3. Component Responsibilities

### 3.1 Telemetry Simulator (`simulator/`)
- Generates deterministic or mildly stochastic endurance race telemetry for **APEX-01** (lap progression, straight/corner speed-RPM-gear profiles, throttle/brake cycles, tyre/brake thermal buildup, and fuel burn).
- Supports configurable tick rate (e.g., 1 Hz) and race duration so live demonstrations complete smoothly within minutes.
- Sends telemetry payloads via `requests` (Python 3.9 compatible) to the Flask ingestion endpoint, optionally authenticating with a JWT token.

### 3.2 Flask Backend & Analytics (`backend/`)
- **API Blueprints / Routes:**
  - `GET /health`: Reports application status, database connectivity, and version.
  - `GET /metrics`: Exposes Prometheus metrics (telemetry packets ingested, active alerts, API request latency/counts, latest `APEX-01` gauges).
  - `POST /api/auth/login`: Issues JWT tokens for protected race-control operations.
  - `POST /api/telemetry`: Validates and stores incoming telemetry, runs alert checks, and triggers lap completion records.
  - `GET /api/telemetry/latest` & `GET /api/telemetry/history`: Returns live snapshot and recent time-series points.
  - `GET /api/analytics/laps` & `GET /api/analytics/strategy`: Uses **Pandas** and **NumPy** to compute lap summaries, tyre/brake temperature averages, fuel consumption per lap, laps remaining, and recommended pit-stop window.
  - `GET /api/alerts` & `POST /api/alerts/<id>/ack`: Lists and acknowledges vehicle condition alerts.
- **Structured Logging:** Emits JSON-formatted logs (timestamp, level, endpoint, status, latency, car ID) to stdout for local troubleshooting and container log aggregation.
- **Python 3.9.11 Compatibility:** Uses standard `typing` annotations (`Optional`, `List`, `Dict`) and dependencies compatible with Python 3.9.

### 3.3 Database Layer (`SQLite` & `PostgreSQL`)
- **Local Development (Windows 11):** Defaults to a local SQLite database file (`instance/raceops.db`, gitignored) so the app runs with zero external services.
- **Docker / Kubernetes:** Driven by `DATABASE_URL` (e.g., `postgresql+psycopg2://...`), enabling seamless promotion from SQLite to PostgreSQL without rewriting business logic.
- **Planned Core Entities:**
  - `race_sessions`: Session metadata (team, car `APEX-01`, status, start/end times).
  - `telemetry_samples`: Time-series sensor readings linked to session and lap number.
  - `lap_summaries`: Aggregated lap duration, avg/max speed, fuel burned, and peak temperatures.
  - `alerts`: Timestamped warning/critical events, metric name, value, threshold, and acknowledgement state.

### 3.4 Frontend Dashboard (`frontend/`)
- Built with **React + Vite + Tailwind CSS + Recharts**.
- **Planned Views:**
  - **Live Race Wall:** Current speed, RPM, gear, fuel remaining, lap counter, and pit-window status card.
  - **Telemetry Charts (Recharts):** Speed/RPM trace, 4-corner tyre & brake thermal trends, and fuel depletion curve.
  - **Alerts & Race Control:** Active warning/critical alert banner with JWT-authenticated acknowledgement.
  - **Race History & Lap Table:** Sortable/scrollable lap summary metrics computed by the backend.

### 3.5 DevOps, Security & Monitoring (`infra/`, `monitoring/`, `.github/workflows/`)
- **Containers (`infra/docker/`):** Multi-stage or lightweight Dockerfiles for `backend` (Python 3.9-slim) and `frontend` (Node build -> Nginx/static serve), orchestrated via `docker-compose.yml` alongside PostgreSQL, Prometheus, and Grafana.
- **Kubernetes (`infra/k8s/`):** Declarative `Deployment`, `Service`, `ConfigMap`, and `Secret` templates for backend, frontend, and PostgreSQL.
- **CI/CD (`.github/workflows/`):** Automated pipeline running `pytest`, `vitest`, `bandit` (SAST), `pip-audit` (dependency vulnerability scan), and Docker build checks.
- **Monitoring (`monitoring/`):** Prometheus scrape configuration targeting Flask `/metrics`, paired with Grafana dashboard JSON / provisioning configs.

---

## 4. End-to-End Data Flow

1. **Generation:** The `simulator` advances `APEX-01` by one tick, updates speed/RPM/gear/temps/fuel, and sends a JSON payload via `POST /api/telemetry`.
2. **Ingestion & Alerting:** Flask validates the payload, stores the row in SQLite/PostgreSQL, checks thermal/fuel rules, and writes any triggered `alerts` row.
3. **Aggregation & Strategy:** On lap change or analytics request, the analytics module loads recent samples into a **Pandas DataFrame** and uses **NumPy** to compute lap statistics, fuel burn rate (`L/lap`), remaining stint laps, and pit-stop recommendation.
4. **Observation:** Flask logs the structured event and updates Prometheus gauges/counters exposed on `/metrics`.
5. **Visualization:** The React UI polls `/api/telemetry/latest`, `/api/analytics/strategy`, `/api/analytics/laps`, and `/api/alerts` to refresh Recharts graphs and engineering KPIs in real time.
