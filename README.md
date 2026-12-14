# GT3 RaceOps

**Cloud-Based Motorsport Race Engineering and DevOps Automation Platform**

GT3 RaceOps is a one-day IBM DevOps and Software Engineering mini-project built for the fictional endurance racing team **Apex Motorsport** and its single GT3 race car, **APEX-01**. The platform simulates a GT3 endurance race, collects live vehicle telemetry, computes lap and stint analytics, generates vehicle condition alerts, calculates pit-stop fuel strategies, and demonstrates end-to-end DevOps practices on Windows 11 and in containers.

---

## Project Status

| Phase | Scope | Status |
| :--- | :--- | :--- |
| **Phase 1–8** | Docs, Flask + SQLite backend, `APEX-01` simulator, React 18 + Recharts UI, Pytest/Vitest/Bandit/`pip-audit`, Docker/Compose/K8s/CI, JSON logging, Prometheus & Grafana configs, final verification & presentation guides | **Completed (Local app/tests/demo verified; Docker/K8s/Grafana runtime configured only)** |

> **Authentication Notice:** For this local single-team demonstration, the REST API is intentionally **unauthenticated**. Production deployments must add authentication and authorization (e.g., JWT bearer validation and role-based access control) before exposing endpoints beyond localhost.

---

## Application Scope

- **Racing Team & Car:** Apex Motorsport — Car `APEX-01` (GT3 class).
- **Race Scenario:** One simulated endurance race session.
- **Vehicle Telemetry:** Speed, RPM, gear, throttle, brake pressure, tyre temperatures, brake temperature, and fuel remaining.
- **Analytics & Strategy:** Lap timing, sector/stint performance analytics (Pandas & NumPy), fuel burn rate, laps-to-empty estimation, and pit-stop window recommendations.
- **Alerting:** Threshold-based vehicle condition warnings (e.g., tyre overheating, brake overheating, critical fuel level).
- **Visualization & History:** Interactive telemetry charts, alert feed, pit-stop strategy panel, and race history view.

---

## Technology Stack

| Layer | Planned Technologies |
| :--- | :--- |
| **Frontend** | React, Vite, Tailwind CSS, Recharts |
| **Backend** | Python 3.9.11, Flask |
| **Analytics** | Pandas, NumPy |
| **Database** | SQLite (local development), PostgreSQL-compatible config (Docker) |
| **Testing** | Pytest (backend/simulator), Vitest (frontend) |
| **Security & DevSecOps** | JWT authentication, Bandit, `pip-audit` |
| **CI/CD & VCS** | Git, GitHub (planned), GitHub Actions |
| **Containers & Orchestration** | Docker, Docker Compose, Kubernetes |
| **Monitoring & Observability** | Prometheus, Grafana, structured logging, `/health` & `/metrics` endpoints |

---

## Verified Local Prerequisites (Windows 11)

| Tool | Verified Version | Compatibility Notes |
| :--- | :--- | :--- |
| **Python** | `3.9.11` | Codebase must stay compatible with Python 3.9 (avoid 3.10+ syntax such as `X \| Y` type unions and `match/case`). |
| **Node.js** | `v24.11.0` | Used for React + Vite + Vitest frontend tooling. |
| **npm** | `11.6.1` | Frontend package manager. |
| **Git** | `2.51.2.windows.1` | Local repository initialized (`master` branch); no remote configured yet. |

---

## Repository Structure

```text
gt3-raceops/
├── .github/workflows/       # GitHub Actions CI & Docker validation workflows (configured)
├── backend/                 # Flask REST API, SQLite models, Pandas/NumPy analytics, JSON logging & Pytest suite
│   ├── app/                 # Modular Flask app (models/, routes/, services/, config.py, extensions.py, logging_config.py)
│   ├── tests/               # Pytest unit, integration, security & observability tests
│   ├── .env.example
│   ├── requirements.txt     # Runtime Python 3.9 dependencies
│   ├── requirements-dev.txt # Dev, test & security scanning dependencies (pytest, bandit, pip-audit)
│   └── run.py
├── frontend/                # React 18 + Vite + Tailwind CSS + Recharts dashboard & Vitest suite
│   ├── src/
│   └── tests/
├── simulator/               # Python 3.9 stdlib APEX-01 GT3 telemetry simulator, CLI & Pytest tests
├── infra/                   # Container & orchestration configs (configured, not executed locally)
│   ├── docker/              # Multi-stage backend/frontend Dockerfiles & Nginx proxy config
│   └── k8s/                 # Kubernetes ConfigMap, PVC, Deployments & Services
├── monitoring/              # Prometheus scrape config & Grafana provisioning/dashboard (configured)
│   ├── prometheus/
│   └── grafana/
├── scripts/                 # Helper scripts (reset_demo_db.ps1 for manual SQLite reset)
├── docs/                    # Project, architecture, demo, verification, course mapping & presentation docs
├── .dockerignore
├── .env.example
├── .gitignore
├── docker-compose.yml
└── README.md
```

---

## Documentation Index

- [Project Overview](docs/PROJECT_OVERVIEW.md) — Beginner-friendly introduction, implemented scope, and tech stack.
- [System Architecture (Current)](docs/ARCHITECTURE.md) — Mermaid architecture diagram distinguishing verified local components from configured infrastructure.
- [Windows Demo Guide](docs/DEMO_GUIDE.md) — Step-by-step PowerShell live demo and safe manual database reset instructions.
- [Presentation & Viva Guide](docs/PRESENTATION_GUIDE.md) — Presentation structure, 5–7 minute script, and examiner Q&A.
- [Verification Report](docs/VERIFICATION_REPORT.md) — Complete Phase 8 regression, live demo, security, and YAML/JSON validation results.
- [IBM Course Mapping](docs/IBM_COURSE_MAPPING.md) — Honest 4-tier classification of all 15 IBM DevOps and Software Engineering courses.
- [Deployment & Infrastructure Guide](docs/DEPLOYMENT.md) — Docker Compose, GitHub Actions CI/CD, monitoring, and Kubernetes commands.
- [Project Requirements (Baseline)](docs/PROJECT_REQUIREMENTS.md), [System Architecture (Baseline)](docs/SYSTEM_ARCHITECTURE.md), and [Agile Backlog](docs/AGILE_BACKLOG.md).

---

## Testing & Security Verification (Phase 5)

```powershell
# Backend & Simulator Pytest suite (29 tests)
backend\.venv\Scripts\pytest.exe -v backend\tests simulator\tests

# Frontend Vitest suite (11 tests) & production build
cd frontend; npm test; npm run build

# Python static security analysis (Bandit) & dependency audit (pip-audit)
backend\.venv\Scripts\bandit.exe -r backend\app simulator -x simulator\tests
backend\.venv\Scripts\pip-audit.exe -r backend\requirements.txt
```

---

## Docker, CI/CD, Monitoring & Kubernetes (Phases 6–7 — Configured, Not Executed Locally)

> `docker`, `promtool`, and `kubectl` are not installed on this Windows 11 host, and no GitHub remote is configured yet. Configurations are authored and YAML/JSON-validated; run the commands below in a Docker/Kubernetes-enabled environment.

```powershell
# Copy Compose env template (sets SECRET_KEY and Grafana admin credentials)
Copy-Item .env.example .env

# Validate and start full stack (Frontend :8080, Prometheus :9090, Grafana :3000)
docker compose config -q
docker compose up --build -d
docker compose ps
docker compose down

# Validate / apply Kubernetes manifests (single-replica SQLite PVC; PostgreSQL needed for >1 replica)
kubectl apply --dry-run=client -f infra/k8s/
kubectl apply -f infra/k8s/
```

### Monitoring Endpoints & Access URLs (When Running via Docker Compose)
- **Backend Readiness & Liveness:** `/health` (app + DB check) and `/health/live` (app process liveness)
- **Backend Prometheus Metrics:** `/metrics` (`raceops_http_requests_total`, `raceops_http_request_duration_seconds`, `raceops_telemetry_records_ingested_total`, `raceops_active_races`)
- **Prometheus UI:** `http://127.0.0.1:9090`
- **Grafana Dashboard:** `http://127.0.0.1:3000` (*GT3 RaceOps — APEX-01 Observability*, auto-provisioned; admin password from `.env`)
