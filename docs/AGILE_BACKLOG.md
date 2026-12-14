# Agile Backlog & One-Day Sprint Plan — GT3 RaceOps

**Methodology:** Agile / Scrum (Adapted for a Single-Day Mini-Project)  
**Product:** GT3 RaceOps (`Apex Motorsport` — `APEX-01`)  
**Current Sprint Status:** Sprint Block 1 (Phase 1) Complete; Blocks 2–5 Planned

---

## 1. Product Backlog (Epics & User Stories)

### Epic 1: Project Foundation & Engineering Governance
- **US-01 (Phase 1 — Done):** *Repository & Documentation Baseline*  
  **As a** race engineering lead, **I want** a clean repository structure, `.gitignore`, requirements, architecture, backlog, and IBM course mapping **so that** the team shares a consistent baseline before writing code.  
  **Story Points:** 2 | **Status:** **Implemented and verified (Phase 1)**  
  **Acceptance Criteria:**
  - Local Git repository initialized with Python/Node/Docker/Windows `.gitignore`.
  - Directory tree covers `backend/`, `frontend/`, `simulator/`, `tests/`, `infra/`, `monitoring/`, `scripts/`, and `docs/`.
  - All 5 core markdown documents exist and reference Python `3.9.11` and single-car `APEX-01` scope consistently.

---

### Epic 2: Telemetry Simulation & Data Persistence
- **US-02 (Phase 2 — Planned):** *APEX-01 Endurance Telemetry Simulator*  
  **As a** race strategist, **I want** a Python simulator generating realistic `APEX-01` telemetry packets (speed, RPM, gear, throttle, brake, 4-wheel tyre temps, brake temp, fuel) **so that** we can test and demonstrate live race operations without a physical car.  
  **Story Points:** 3 | **Status:** Planned  
  **Acceptance Criteria:**
  - Simulator runs on Python `3.9.11` on Windows 11.
  - Emits valid JSON telemetry packets at a configurable tick interval across multiple laps.
  - Simulates realistic fuel burn, thermal rise under heavy braking/cornering, and pit-stop reset or low-fuel scenarios.

- **US-03 (Phase 2 — Planned):** *Telemetry Ingestion & SQLite/PostgreSQL Persistence*  
  **As a** backend engineer, **I want** a Flask REST API that validates and stores `APEX-01` telemetry in SQLite locally (and supports PostgreSQL via `DATABASE_URL`) **so that** live and historical race data are reliably persisted.  
  **Story Points:** 5 | **Status:** Planned  
  **Acceptance Criteria:**
  - `POST /api/telemetry` validates required fields and returns `201 Created` (or `400` on invalid input).
  - `GET /api/telemetry/latest` and `GET /api/telemetry/history` return accurate persisted data.
  - Database connection switches cleanly via `DATABASE_URL` without code edits.

---

### Epic 3: Race Analytics, Pit Strategy & Alerting
- **US-04 (Phase 3 — Planned):** *Lap Timing & Stint Analytics (Pandas/NumPy)*  
  **As a** performance engineer, **I want** automated lap summaries (lap duration, average/max speed, peak tyre/brake temps, fuel burned) **so that** I can evaluate `APEX-01` stint consistency.  
  **Story Points:** 5 | **Status:** Planned  
  **Acceptance Criteria:**
  - `GET /api/analytics/laps` computes lap statistics using Pandas and NumPy.
  - Handles partial/in-progress laps gracefully without division-by-zero errors.

- **US-05 (Phase 3 — Planned):** *Fuel Burn & Pit-Stop Strategy Calculator*  
  **As a** race strategist, **I want** real-time fuel burn rate, estimated laps remaining, and a recommended pit-stop lap window **so that** `APEX-01` never runs out of fuel on track.  
  **Story Points:** 3 | **Status:** Planned  
  **Acceptance Criteria:**
  - `GET /api/analytics/strategy` returns `fuel_remaining_liters`, `avg_fuel_per_lap`, `estimated_laps_remaining`, and `recommended_pit_lap` / status (`OK`, `PIT_SOON`, `PIT_NOW`).

- **US-06 (Phase 3 — Planned):** *Vehicle Condition Alerts*  
  **As a** race engineer, **I want** automatic `WARNING` and `CRITICAL` alerts when tyre temp, brake temp, RPM, or fuel cross safety thresholds **so that** mechanical risks are caught immediately.  
  **Story Points:** 3 | **Status:** Planned  
  **Acceptance Criteria:**
  - Alerts are automatically generated during ingestion when thresholds are breached.
  - `GET /api/alerts` lists active/recent alerts, and `POST /api/alerts/<id>/ack` marks an alert acknowledged.

---

### Epic 4: Security, Observability & Engineering Dashboard
- **US-07 (Phase 4 — Planned):** *JWT Auth & DevSecOps Hygiene*  
  **As a** platform owner, **I want** JWT authentication on race-control/acknowledgement endpoints plus `bandit` and `pip-audit` scans **so that** race controls are protected and vulnerabilities are detected early.  
  **Story Points:** 3 | **Status:** Planned  
  **Acceptance Criteria:**
  - `POST /api/auth/login` returns a signed JWT for valid credentials.
  - Protected routes reject unauthenticated requests with `401 Unauthorized`.
  - `bandit` and `pip-audit` run cleanly with zero unaddressed high-severity issues.

- **US-08 (Phase 4 — Planned):** *Race Engineering Dashboard (React + Recharts)*  
  **As a** race engineer, **I want** a responsive live dashboard showing telemetry KPIs, Recharts graphs, lap history, alerts, and pit strategy **so that** I can monitor `APEX-01` at a glance during the race.  
  **Story Points:** 5 | **Status:** Planned  
  **Acceptance Criteria:**
  - Built with React, Vite, Tailwind CSS, and Recharts.
  - Polls backend API smoothly, displays live gauges/cards, time-series charts, active alerts, and pit-stop window.
  - Core UI logic/components verified with `vitest`.

---

### Epic 5: Automated Testing, Packaging & Observability Config
- **US-09 (Phase 5 — Planned):** *Pytest Suite, `/health`, `/metrics` & Structured Logging*  
  **As a** DevOps engineer, **I want** automated Pytest tests, JSON structured logs, `/health`, and Prometheus `/metrics` **so that** reliability is verified and runtime health is observable.  
  **Story Points:** 3 | **Status:** Planned  
  **Acceptance Criteria:**
  - `pytest` passes all API, analytics, strategy, alert, and simulator unit/integration tests.
  - `/health` returns `200 OK` with DB status; `/metrics` returns valid Prometheus exposition format.

- **US-10 (Phase 6 — Planned):** *CI/CD, Containers, Kubernetes & Monitoring Manifests*  
  **As a** DevOps engineer, **I want** GitHub Actions CI/CD workflows, Dockerfiles + `docker-compose.yml`, Kubernetes manifests, and Prometheus/Grafana configs **so that** the platform is ready for reproducible cloud deployment.  
  **Story Points:** 5 | **Status:** Planned  
  **Acceptance Criteria:**
  - GitHub Actions YAML, Dockerfiles, Compose file, K8s YAML, and Prometheus/Grafana configs created and syntax-validated.
  - Any artifact requiring external infrastructure (e.g., remote GitHub runner, live K8s cluster) is explicitly tagged as configured-not-executed unless executed locally.

---

## 2. Realistic One-Day Sprint Plan

**Sprint Goal:** Deliver a working local end-to-end `APEX-01` race operations demo (Simulator -> Flask + SQLite + Analytics/Alerts/JWT -> React/Recharts UI -> Automated Tests & Security Scans), followed by validated DevOps packaging and monitoring configs.

| Time / Block | Phase | Focus & Deliverables | Demo Priority |
| :--- | :--- | :--- | :--- |
| **Block 1 (~45 min)** | **Phase 1** | Repo init, folder structure, `.gitignore`, requirements, architecture, backlog, IBM 15-course map. | **Completed** |
| **Block 2 (~90 min)** | **Phase 2** | Flask skeleton, SQLite/PostgreSQL models, `/health`, telemetry ingestion/query endpoints, and `APEX-01` Python simulator. | **Critical (Core Loop)** |
| **Block 3 (~90 min)** | **Phase 3** | Pandas/NumPy lap analytics, fuel/pit-stop strategy engine, alert rules, JWT auth, structured logging, `/metrics`, and `pytest` + `bandit` + `pip-audit`. | **Critical (Core Intelligence)** |
| **Block 4 (~90 min)** | **Phase 4** | React + Vite + Tailwind + Recharts dashboard, alert ack flow, race history table, `vitest` tests, and live local end-to-end dry run. | **Critical (Live UI Demo)** |
| **Block 5 (~60 min)** | **Phase 5** | Dockerfiles, `docker-compose.yml` (with PostgreSQL/Prometheus/Grafana), Kubernetes YAML, GitHub Actions CI YAML, and final verification. | **High (DevOps Packaging)** |

### Prioritization Rule for Today
If time tightens, **Blocks 2–4 (working end-to-end local simulation, analytics, security, tests, and live UI demo)** take strict priority over optional cluster execution of Kubernetes or remote cloud deployments.
