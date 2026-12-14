# Project Overview — GT3 RaceOps

**GT3 RaceOps** is a Cloud-Based Motorsport Race Engineering and DevOps Automation Platform built as a one-day IBM DevOps and Software Engineering mini-project.

---

## 1. Purpose & Story

Endurance motorsport teams rely on continuous telemetry from their race cars to monitor mechanical health, driver inputs, tyre temperatures, and fuel usage. In this project, we model a single fictional GT3 team—**Apex Motorsport**—running one GT3 race car—**APEX-01**—across simulated endurance sessions.

Instead of focusing only on application code, GT3 RaceOps pairs a working full-stack telemetry platform with automated testing, static and dependency security scanning, structured observability, containerization, CI/CD pipelines, and Kubernetes manifests.

---

## 2. Implemented Capabilities vs. Deferred Scope

### Implemented and Verified Locally
- **Flask REST API & SQLite Database (`backend/`):** Manages race sessions (`Race`), stores time-series sensor packets (`Telemetry`), aggregates per-lap metrics (`Lap`), validates physical bounds, adds security headers, and exposes `/health`, `/health/live`, and `/metrics`.
- **Pandas & NumPy Analytics (`backend/app/services/analytics_service.py`):** Computes average speed, maximum speed, average RPM, total/per-lap fuel consumption, and per-corner/overall tyre temperature averages.
- **GT3 Telemetry Simulator (`simulator/`):** Python 3.9 standard-library simulator modeling a 7,000 m Spa-inspired circuit (straights, braking zones, slow/medium/fast corners), 6-speed gearbox & RPM coupling, fuel burn, and 5 scenarios (`NORMAL_RACE`, `TYRE_OVERHEATING`, `BRAKE_OVERHEATING`, `LOW_FUEL`, `PERFORMANCE_DEGRADATION`) with interactive CLI controls.
- **Race Engineering Dashboard (`frontend/`):** React 18 + Vite + Tailwind CSS + Recharts + Lucide React dark control-room UI displaying backend/race status, Start/Finish controls, live telemetry KPIs, 4-corner tyre temperatures, 4 Recharts history charts, session analytics, and Apex Motorsport / `APEX-01` specs.
- **Automated Testing, Security & Observability:** 31 Pytest tests, 11 Vitest tests, Bandit static analysis, `pip-audit` dependency audit, and single-line JSON structured logging.

### Configured (Static Validated, Not Executed Locally)
- **Containers & Compose:** Multi-stage Dockerfiles (`infra/docker/`), Nginx proxy (`nginx.conf`), and `docker-compose.yml` (`backend`, `frontend`, `prometheus`, `grafana`).
- **CI/CD & Kubernetes:** GitHub Actions workflows (`.github/workflows/ci.yml`, `docker.yml`), Kubernetes manifests (`infra/k8s/`), and Prometheus/Grafana configs (`monitoring/`).

### Planned or Deferred (Not Implemented in Current Demo)
- JWT authentication/authorization (the local demonstration API is unauthenticated).
- Automated vehicle alert rules table & pit-stop strategy calculator.
- Live PostgreSQL, cloud deployment, or multi-replica Kubernetes scaling.

---

## 3. Technology Stack

| Layer | Technologies Used |
| :--- | :--- |
| **Frontend** | React 18, Vite, Tailwind CSS, Recharts, Lucide React |
| **Backend** | Python `3.9.11`, Flask `3.1.3`, Flask-SQLAlchemy, Flask-CORS |
| **Analytics** | Pandas `2.2.3`, NumPy `1.26.4` |
| **Database** | SQLite (local development & single-replica container demo) |
| **Simulator** | Python `3.9.11` standard library (`http.client`, `dataclasses`, `argparse`) |
| **Testing** | Pytest `8.3.4`, Vitest `2.1.9`, React Testing Library |
| **Security** | Bandit `1.8.6`, `pip-audit` `2.9.0`, security headers, strict payload validation |
| **Observability** | `prometheus-client`, structured JSON logging, Prometheus & Grafana configs |
| **CI/CD & Packaging** | Git, GitHub Actions, Docker, Docker Compose, Nginx, Kubernetes manifests |
