# Deployment & Infrastructure Guide — GT3 RaceOps

**Status:** Phases 6–7 Configurations Authored & YAML/JSON-Validated (`docker`, `promtool`, and `kubectl` are not installed on the current local Windows 11 machine, so container builds, Prometheus scraping, Grafana rendering, and cluster rollout have **not** been executed here).

---

## 1. Docker & Docker Compose

### Artifacts
- [.dockerignore](file:///d:/B-Tech/IBM-DevOps/gt3-raceops/.dockerignore) — Excludes `.venv/`, `node_modules/`, `.env` files, `*.db`, `backend/instance/`, and `frontend/dist/` from build contexts.
- [.env.example](file:///d:/B-Tech/IBM-DevOps/gt3-raceops/.env.example) — Root Compose environment template (`SECRET_KEY`, `GRAFANA_ADMIN_USER`, `GRAFANA_ADMIN_PASSWORD`).
- [infra/docker/backend.Dockerfile](file:///d:/B-Tech/IBM-DevOps/gt3-raceops/infra/docker/backend.Dockerfile) — Multi-stage `python:3.9-slim` image running as non-root user `raceops`, persisting SQLite at `/data/raceops.db` via `DATABASE_URL=sqlite:////data/raceops.db`.
- [infra/docker/frontend.Dockerfile](file:///d:/B-Tech/IBM-DevOps/gt3-raceops/infra/docker/frontend.Dockerfile) — Multi-stage `node:24-alpine` build served by `nginx:1.27-alpine`.
- [infra/docker/nginx.conf](file:///d:/B-Tech/IBM-DevOps/gt3-raceops/infra/docker/nginx.conf) — Serves the React SPA and proxies `/api/` and `/health` to `http://backend:5000`.
- [docker-compose.yml](file:///d:/B-Tech/IBM-DevOps/gt3-raceops/docker-compose.yml) — Orchestrates `backend` (internal port `5000`), `frontend` (host port `8080:80`), `prometheus` (host port `9090:9090`), and `grafana` (host port `3000:3000`) on bridge network `raceops-net` with persistent named volumes (`raceops_sqlite_data`, `prometheus_data`, `grafana_data`).

### Commands (Run on a Docker-enabled host)

```powershell
# Prepare root Compose secrets (do not commit .env)
Copy-Item .env.example .env

# Validate Compose configuration
docker compose config -q

# Build and start all services (backend, frontend, prometheus, grafana)
docker compose up --build -d

# Inspect container status and structured JSON backend logs
docker compose ps
docker compose logs -f backend
docker compose logs -f frontend prometheus grafana

# Access URLs
# - Frontend Dashboard: http://127.0.0.1:8080
# - Health / Liveness:  http://127.0.0.1:8080/health  (and /health/live on backend)
# - Prometheus UI:      http://127.0.0.1:9090
# - Grafana UI:         http://127.0.0.1:3000  (admin credentials from .env)

# Optional: stream simulator telemetry through the Nginx proxy
backend\.venv\Scripts\python.exe simulator\run_simulator.py --backend-url http://127.0.0.1:8080 --laps 3 --speed 15

# Verify SQLite persistence across backend restart
docker compose restart backend
Invoke-RestMethod -Uri http://127.0.0.1:8080/api/race/current

# Stop containers cleanly (preserves SQLite, Prometheus, and Grafana volumes)
docker compose down
```

> **Note:** Only `frontend` (`8080`), `prometheus` (`9090`), and `grafana` (`3000`) publish ports to the host. `backend` port `5000` remains private inside `raceops-net`.

---

## 1A. Monitoring & Observability Architecture (`monitoring/`)

- **Backend Instrumentation ([extensions.py](file:///d:/B-Tech/IBM-DevOps/gt3-raceops/backend/app/extensions.py), [logging_config.py](file:///d:/B-Tech/IBM-DevOps/gt3-raceops/backend/app/logging_config.py), [health.py](file:///d:/B-Tech/IBM-DevOps/gt3-raceops/backend/app/routes/health.py)):**
  - `GET /health` reports both `"application": "up"` and `"database": "connected" | "disconnected"` (`503` on DB failure).
  - `GET /health/live` reports process availability (`200`) independent of database connectivity.
  - `GET /metrics` exposes `raceops_http_requests_total`, `raceops_http_request_duration_seconds`, `raceops_telemetry_records_ingested_total`, and `raceops_active_races`.
  - Structured single-line JSON logs record `race_started`, `race_finished`, `telemetry_ingestion_error`, `api_client_error`, `api_server_error`, and `database_health_failure` without secrets.
- **Prometheus ([prometheus.yml](file:///d:/B-Tech/IBM-DevOps/gt3-raceops/monitoring/prometheus/prometheus.yml)):** Scrapes `backend:5000/metrics` every `5s` (`job="gt3-raceops-backend"`) and Prometheus self-metrics (`localhost:9090`).
- **Grafana ([datasource.yml](file:///d:/B-Tech/IBM-DevOps/gt3-raceops/monitoring/grafana/provisioning/datasources/datasource.yml), [dashboard.yml](file:///d:/B-Tech/IBM-DevOps/gt3-raceops/monitoring/grafana/provisioning/dashboards/dashboard.yml), [gt3-raceops-overview.json](file:///d:/B-Tech/IBM-DevOps/gt3-raceops/monitoring/grafana/dashboards/gt3-raceops-overview.json)):**
  - Auto-provisions Prometheus datasource (`http://prometheus:9090`, uid `prometheus`) and dashboard **GT3 RaceOps — APEX-01 Observability** with 6 panels:
    1. **Backend Availability** (`up{job="gt3-raceops-backend"}`)
    2. **Active Race Count** (`raceops_active_races`)
    3. **Telemetry Ingestion Rate** (`rate(raceops_telemetry_records_ingested_total[1m])`)
    4. **HTTP Request Rate** (`sum(rate(raceops_http_requests_total[1m]))` & by `endpoint`)
    5. **HTTP Error Rate (4xx / 5xx)** (`sum(rate(raceops_http_requests_total{status=~"4..|5.."}[1m]))` & `5xx`)
    6. **HTTP Request Latency** (p95 & average from `raceops_http_request_duration_seconds_*`)
  - **Known Limitation:** Host/container CPU and memory panels are omitted because no container exporter (such as cAdvisor) could be verified without Docker locally.

---

## 2. GitHub Actions CI/CD

- [.github/workflows/ci.yml](file:///d:/B-Tech/IBM-DevOps/gt3-raceops/.github/workflows/ci.yml):
  - **Backend & Simulator Pytest:** Matrix across Python `3.9` (local baseline) and `3.11` (evaluation).
  - **Frontend Vitest & Build:** Node.js `24`, `npm ci`, `npm test`, `npm run build`.
  - **Security Scans:** `bandit` and `pip-audit -r backend/requirements.txt` (does **not** suppress unresolved vulnerabilities).
- [.github/workflows/docker.yml](file:///d:/B-Tech/IBM-DevOps/gt3-raceops/.github/workflows/docker.yml):
  - Validates `docker compose config -q` and builds both images locally on the runner (`push: false`, no registry credentials invented).

---

## 3. Kubernetes Manifests (`infra/k8s/`)

- [configmap.yaml](file:///d:/B-Tech/IBM-DevOps/gt3-raceops/infra/k8s/configmap.yaml) — Non-sensitive environment settings (`FLASK_ENV`, `HOST`, `PORT`, `DATABASE_URL`, `CORS_ORIGINS`).
- [pvc.yaml](file:///d:/B-Tech/IBM-DevOps/gt3-raceops/infra/k8s/pvc.yaml) — `PersistentVolumeClaim` (`raceops-sqlite-pvc`, `ReadWriteOnce`, `1Gi`).
- [backend-deployment.yaml](file:///d:/B-Tech/IBM-DevOps/gt3-raceops/infra/k8s/backend-deployment.yaml) — `replicas: 1`, `strategy: Recreate`, `/health` probes, resource requests/limits.
- [backend-service.yaml](file:///d:/B-Tech/IBM-DevOps/gt3-raceops/infra/k8s/backend-service.yaml) — `ClusterIP` service named `backend` on port `5000`.
- [frontend-deployment.yaml](file:///d:/B-Tech/IBM-DevOps/gt3-raceops/infra/k8s/frontend-deployment.yaml) — `replicas: 1`, `/` HTTP probes, resource requests/limits.
- [frontend-service.yaml](file:///d:/B-Tech/IBM-DevOps/gt3-raceops/infra/k8s/frontend-service.yaml) — `ClusterIP` service `raceops-frontend` on port `80`.

### Scaling Caveat (SQLite vs. PostgreSQL)
`backend-deployment.yaml` intentionally pins **`replicas: 1`** with `strategy: Recreate` because SQLite uses a `ReadWriteOnce` volume and single-writer file locking. Scaling horizontally across multiple backend pods requires migrating `DATABASE_URL` to a shared **PostgreSQL** service (and removing SQLite PVC coupling).

### Commands (Run against an active Kubernetes cluster)

```powershell
# Client-side validation / dry-run
kubectl apply --dry-run=client -f infra/k8s/

# Deploy manifests (after loading gt3-raceops-backend:latest & gt3-raceops-frontend:latest into cluster)
kubectl apply -f infra/k8s/
kubectl get pods,svc,pvc

# Port-forward frontend locally
kubectl port-forward svc/raceops-frontend 8080:80
```
