# Project Requirements — GT3 RaceOps

**Document Status:** Phase 1 Baseline (Planned Specification)  
**Team / Asset:** Apex Motorsport — Car `APEX-01`  
**Target Environment:** Windows 11 (Local Development, Python 3.9.11, Node.js v24.11.0) & Docker/Kubernetes (Containerized Deployment)

---

## 1. Purpose & Project Scope

GT3 RaceOps is a focused, one-day mini-project simulating a race engineering platform for a single GT3 endurance team (**Apex Motorsport**) operating one car (**APEX-01**) during one simulated endurance race. The goal is to deliver a reliable, working end-to-end demonstration while showcasing core software engineering and DevOps practices.

### In Scope
- Simulation of one GT3 car (`APEX-01`) across a multi-lap endurance race.
- Ingestion, storage, and querying of vehicle telemetry packets.
- Automated lap timing, stint performance analytics, and fuel/pit-stop strategy calculation using Pandas and NumPy.
- Rule-based vehicle condition alerting.
- Web-based race engineering dashboard built with React, Vite, Tailwind CSS, and Recharts.
- JWT-protected race control actions and DevSecOps checks (`bandit`, `pip-audit`).
- Automated unit/integration tests (`pytest`, `vitest`), container manifests, Kubernetes deployment manifests, and Prometheus/Grafana monitoring configurations.

### Out of Scope
- Multi-team or multi-car championship management.
- Real hardware CAN-bus/OBD-II ingestion or live circuit timing feeds.
- Distributed message brokers (e.g., Kafka) or heavy microservices splits that jeopardize same-day delivery.

---

## 2. Functional Requirements

| ID | Requirement | Description | Priority | Status |
| :--- | :--- | :--- | :--- | :--- |
| **FR-01** | **Telemetry Simulation** | Simulator generates realistic `APEX-01` race packets at a configurable interval containing: timestamp, lap number, speed (km/h), RPM, gear (1–6), throttle (%), brake (%), tyre temperatures (FL/FR/RL/RR °C), brake temperature (°C), and fuel remaining (liters). | Must Have | Planned |
| **FR-02** | **Telemetry Ingestion API** | Flask backend exposes a REST endpoint (`POST /api/telemetry`) to validate and persist incoming telemetry samples and evaluate alert thresholds. | Must Have | Planned |
| **FR-03** | **Live & Historical Query API** | Backend exposes endpoints to fetch latest car state, recent telemetry time series, completed lap summaries, and race history (`GET /api/...`). | Must Have | Planned |
| **FR-04** | **Lap & Performance Analytics** | Pandas and NumPy compute lap times, average/max speed, throttle/brake utilization, tyre/brake thermal trends, and rolling stint averages. | Must Have | Planned |
| **FR-05** | **Fuel & Pit-Stop Strategy** | Backend calculates average fuel consumption per lap, estimated remaining laps on current fuel, and recommended pit-stop lap window relative to target stint/race distance. | Must Have | Planned |
| **FR-06** | **Vehicle Condition Alerts** | System automatically raises `WARNING` or `CRITICAL` alerts when thresholds are exceeded (e.g., tyre temp > 105 °C, brake temp > 750 °C, fuel < 15 L) and exposes active/historical alerts. | Must Have | Planned |
| **FR-07** | **Authentication (JWT)** | Protected endpoints (e.g., simulator control, race reset, alert acknowledgement) require a valid JWT bearer token obtained from an authentication endpoint (`POST /api/auth/login`). | Should Have | Planned |
| **FR-08** | **Race Engineering Dashboard** | React UI displays live telemetry KPIs, Recharts time-series graphs (speed/RPM, tyre & brake temps, fuel burn), lap history table, active alerts banner/list, and pit-stop strategy widget. | Must Have | Planned |
| **FR-09** | **Observability Endpoints** | Backend exposes `/health` (liveness/readiness JSON) and `/metrics` (Prometheus-format counters/gauges/histograms) plus structured JSON logs. | Should Have | Planned |

---

## 3. Non-Functional Requirements

| Category | Requirement | Details |
| :--- | :--- | :--- |
| **NFR-01: Python 3.9.11 Compatibility** | All Python backend, analytics, and simulator code must run cleanly on Python `3.9.11`. | Avoid Python 3.10+ syntax (`X \| Y` union annotations, `match/case`) and pin dependency versions supporting Python 3.9 (e.g., `typing.Optional`, `typing.List`, `typing.Dict`). |
| **NFR-02: Windows 11 Compatibility** | Local development, testing, and demo execution must work natively on Windows 11 PowerShell/CMD. | Use `pathlib.Path` for file paths, avoid POSIX-only shell assumptions in Python/scripts, and use SQLite locally without requiring Linux-only services. |
| **NFR-03: Database Portability** | Seamless switch between local SQLite and containerized PostgreSQL. | Configure database connection via `DATABASE_URL` environment variable with SQLAlchemy/portable SQL types. |
| **NFR-04: Maintainability & Simplicity** | Clean, modular single-service Flask backend + standalone simulator + SPA frontend. | Follow PEP 8, clear separation of routes, services, models, and analytics helpers. |
| **NFR-05: Testability** | Automated tests verify core API, analytics, pit strategy, alerting, and UI components. | Target fast, deterministic test execution via `pytest` and `vitest`. |
| **NFR-06: Security Hygiene** | Secrets externalized via environment variables; static security checks integrated. | No hardcoded production secrets; run `bandit` for static code security and `pip-audit` for dependency vulnerabilities. |

---

## 4. Telemetry Signal Specification (`APEX-01`)

| Signal | Unit | Expected Range (GT3) | Alert Threshold (Planned) |
| :--- | :--- | :--- | :--- |
| `speed_kmh` | km/h | `0 – 295` | — |
| `rpm` | RPM | `1,800 – 8,500` | Warning > `8,300` |
| `gear` | integer | `1 – 6` (or `0` neutral/pit) | — |
| `throttle_pct` | % | `0 – 100` | — |
| `brake_pct` | % | `0 – 100` | — |
| `tyre_temp_fl/fr/rl/rr` | °C | `65 – 115` | Warning > `105 °C`, Critical > `112 °C` |
| `brake_temp_c` | °C | `250 – 850` | Warning > `720 °C`, Critical > `800 °C` |
| `fuel_liters` | L | `0 – 120` | Warning < `15 L`, Critical < `8 L` |
