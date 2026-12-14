# IBM DevOps and Software Engineering Course Mapping — GT3 RaceOps

This document maps all **15 courses** of the **IBM DevOps and Software Engineering Professional Certificate** to GT3 RaceOps artifacts.

> **Engineering Honesty Note:** Mapping a course concept does **not** mean the full scope of that course is implemented in production. Every item is explicitly classified into one of four categories:
> 1. **Implemented and verified** — Built, executed, and verified working in this workspace.
> 2. **Configured but not executed** — Authored and statically syntax-validated (e.g., YAML/JSON), but not executed live due to missing local tools (`docker`, `promtool`, `kubectl`) or no remote GitHub runner.
> 3. **Documented or partially demonstrated** — Core concept demonstrated at mini-project scale or documented in architecture/guides, with full enterprise scope outside current build.
> 4. **Planned or not implemented** — Deferred from current scope.

---

## Course-by-Course Mapping (All 15 Courses)

| # | IBM Course Title | GT3 RaceOps Artifact / Capability | Status Classification |
| :---: | :--- | :--- | :--- |
| **1** | **Introduction to DevOps** | End-to-end DevOps workflow connecting planning, coding, testing, DevSecOps, packaging, and observability ([ARCHITECTURE.md](ARCHITECTURE.md), [README.md](../README.md)). | • **Implemented and verified** (Local dev, test, security & observability loop)<br>• **Configured but not executed** (CI/CD & container runtime automation) |
| **2** | **Introduction to Cloud Computing** | Twelve-factor env configuration (`DATABASE_URL`, `.env.example`, `backend/app/config.py`) and stateless API design. | • **Documented or partially demonstrated** (Local env-driven config & SQLite persistence)<br>• **Planned or not implemented** (Live cloud provider / PostgreSQL deployment) |
| **3** | **Introduction to Agile Development and Scrum** | Epics, user stories, acceptance criteria, and sprint plan in [AGILE_BACKLOG.md](AGILE_BACKLOG.md). | • **Documented or partially demonstrated** (Backlog & one-day sprint plan authored and followed) |
| **4** | **Introduction to Software Engineering** | Requirements ([PROJECT_REQUIREMENTS.md](PROJECT_REQUIREMENTS.md)), modular 3-tier architecture (`simulator/`, `backend/app/`, `frontend/src/`), and clean code separation. | • **Implemented and verified** |
| **5** | **Linux Commands & Shell Scripting Essentials** | PowerShell reset script ([scripts/reset_demo_db.ps1](../scripts/reset_demo_db.ps1)) and container shell commands in Dockerfiles (`infra/docker/`). | • **Implemented and verified** (Windows PowerShell script & local CLI)<br>• **Configured but not executed** (Linux container builds/entrypoints) |
| **6** | **Git and GitHub Essentials** | Local Git repository (`git init`), comprehensive `.gitignore` (verified ignoring `.env`, `*.db`, `frontend/dist/`), and commit plan. | • **Implemented and verified** (Local Git & `.gitignore`)<br>• **Planned or not implemented** (GitHub remote creation & push await user approval) |
| **7** | **Python for Data Science, AI & Development** | Pandas & NumPy analytics (`backend/app/services/analytics_service.py`: avg/max speed, avg RPM, fuel burn, avg tyre temp). | • **Implemented and verified** (Basic analytics)<br>• **Planned or not implemented** (AI / advanced pit-stop strategy) |
| **8** | **Python Project for AI and Application Development** | Modular Flask REST API (`backend/app/`), SQLAlchemy models (`Race`, `Telemetry`, `Lap`), and standalone Python 3.9 `APEX-01` simulator (`simulator/`). | • **Implemented and verified** |
| **9** | **Containers & Kubernetes Essentials** | Multi-stage `backend.Dockerfile` & `frontend.Dockerfile`, `nginx.conf`, `docker-compose.yml`, and Kubernetes manifests (`infra/k8s/`). | • **Configured but not executed** (All YAML syntax-validated; `docker` & `kubectl` not installed locally) |
| **10** | **Application Development using Microservices and Serverless** | Decoupled `simulator/`, `backend/` REST API, and `frontend/` SPA communicating via HTTP/JSON contracts. | • **Documented or partially demonstrated** (3 decoupled services over HTTP/JSON; serverless functions not used) |
| **11** | **Introduction to Test Driven Development (TDD)** | 31 Pytest tests (including red-green validation tests in `backend/tests/test_security_and_validation.py`) + 11 Vitest tests (`frontend/tests/`). | • **Implemented and verified** |
| **12** | **Continuous Integration & Continuous Delivery (CI/CD)** | GitHub Actions workflows (`.github/workflows/ci.yml` with Python 3.9/3.11 matrix & `.github/workflows/docker.yml`). | • **Configured but not executed** (YAML validated; no GitHub remote/runner) |
| **13** | **Security for Professionals and DevOps Professionals (DevSecOps)** | `.env` gitignore hygiene, strict validation, security headers, sanitized `/health`, **Bandit** (`0` High/Medium, `1` Low `B311`), and **pip-audit** (`Flask`/`Flask-Cors` upgraded; Python 3.9 `python-dotenv` advisory documented). | • **Implemented and verified** (Validation, headers, Bandit & `pip-audit` scans)<br>• **Planned or not implemented** (JWT authentication & authorization omitted in demo scope) |
| **14** | **Monitoring and Observability for Development and DevOps** | `/health`, `/health/live`, Prometheus `/metrics`, single-line JSON logging (`logging_config.py`), `prometheus.yml`, and Grafana provisioning + 6-panel dashboard (`gt3-raceops-overview.json`). | • **Implemented and verified** (Backend endpoints, metrics & JSON logging)<br>• **Configured but not executed** (Prometheus scraping & Grafana dashboard UI) |
| **15** | **DevOps Capstone Project** | Integrated GT3 RaceOps platform combining simulator, Flask backend, SQLite, Pandas/NumPy, React dashboard, tests, security scans, and DevOps configs. | • **Implemented and verified** (Local end-to-end demo & automated verification)<br>• **Configured but not executed** (Containerized & orchestrated runtime) |
