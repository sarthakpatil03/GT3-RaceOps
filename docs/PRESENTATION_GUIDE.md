# Presentation & Viva Guide — GT3 RaceOps

**Project:** GT3 RaceOps — Cloud-Based Motorsport Race Engineering and DevOps Automation Platform  
**Team / Car:** Apex Motorsport — `APEX-01` (GT3 Endurance)

---

## 1. Key Presentation Topics

1. **Project Introduction:** GT3 RaceOps is a full-stack motorsport telemetry and DevOps platform built for a single endurance team (**Apex Motorsport**) and car (**APEX-01**).
2. **Problem Statement:** Race engineers need real-time visibility into vehicle health (speed, RPM, gear, fuel, tyre/brake temperatures) and reliable software delivery pipelines, while manual monitoring or ad-hoc scripts fail under race-day pressure.
3. **Proposed Solution:** A modular 3-tier platform combining a Python GT3 telemetry simulator, a Flask REST API + SQLite persistence + Pandas/NumPy analytics engine, a React + Recharts dark control-room dashboard, and full DevSecOps, CI/CD, containerization, and observability artifacts.
4. **Architecture Explanation:** The simulator streams JSON telemetry over HTTP to Flask; Flask validates physical bounds, persists `Race`, `Telemetry`, and `Lap` records in SQLite, computes analytics via Pandas/NumPy, emits structured JSON logs and Prometheus metrics, and serves data to the React SPA via Vite/Nginx proxy.
5. **Technology Stack:** Python `3.9.11`, Flask `3.1.3`, SQLAlchemy, SQLite, Pandas, NumPy, React 18, Vite, Tailwind CSS, Recharts, Pytest, Vitest, Bandit, `pip-audit`, Docker, Docker Compose, GitHub Actions, Kubernetes, Prometheus, Grafana.
6. **Main Features:** Race lifecycle control (`start`/`current`/`finish`), 13-signal telemetry ingestion with validation, 5 simulator incident scenarios (`NORMAL_RACE`, `TYRE_OVERHEATING`, `BRAKE_OVERHEATING`, `LOW_FUEL`, `PERFORMANCE_DEGRADATION`), live Recharts graphs, and session analytics.
7. **DevOps Lifecycle:** Planning & Agile backlog -> Git version control -> TDD & automated Pytest/Vitest -> Bandit & `pip-audit` DevSecOps -> Docker & Compose packaging -> GitHub Actions CI/CD -> Kubernetes manifests -> `/health`, `/metrics`, JSON logs, Prometheus & Grafana.
8. **IBM Course Mapping:** Maps all 15 courses of the IBM DevOps and Software Engineering Professional Certificate with honest distinction between locally verified work and configured-not-executed infrastructure (see [IBM_COURSE_MAPPING.md](IBM_COURSE_MAPPING.md)).
9. **Testing & Security Results:** Automated Pytest + Vitest test suites, Vite production build, Bandit static analysis (`0` High/Medium), `pip-audit` dependency check (4 runtime CVEs patched; Python 3.9 constraint documented transparently).
10. **Monitoring & Deployment Approach:** Local execution runs natively on Windows 11; containerized deployment (`docker-compose.yml` + `infra/docker/`) and single-replica Kubernetes (`infra/k8s/`) + Prometheus/Grafana (`monitoring/`) are authored and YAML/JSON-validated.
11. **Limitations & Future Improvements:** No local Docker/kubectl runtime to execute containers live; unauthenticated demo API; SQLite single-writer limit; Python 3.9.11 dependency ceiling for `python-dotenv`. Future upgrades: Python 3.11+, PostgreSQL, JWT auth, alert engine, pit-stop strategy, and cloud K8s rollout.
12. **Conclusion:** GT3 RaceOps demonstrates practical end-to-end software engineering and DevOps discipline in a clean, repeatable local demo.

---

## 2. 5–7 Minute Presentation Script

> **Slide 1 — Introduction & Problem (0:45):**  
> "Hello everyone. Our project is **GT3 RaceOps**, a motorsport race engineering and DevOps automation platform built for a fictional endurance racing team, **Apex Motorsport**, and its car **APEX-01**. In endurance racing, engineers must track speed, engine RPM, fuel burn, brake heat, and tyre temperatures continuously. Without structured telemetry and reliable software automation, teams risk mechanical failure or bad strategy calls."
>
> **Slide 2 — Solution & Architecture (1:15):**  
> "We built a modular three-tier system. First, a Python **GT3 telemetry simulator** drives APEX-01 around a 7-kilometer circuit with straights, braking zones, and corners, generating 13 live vehicle signals and supporting incident scenarios like tyre overheating. Second, a **Flask backend** validates every telemetry packet, stores `Race`, `Telemetry`, and `Lap` records in **SQLite**, and uses **Pandas and NumPy** to compute average speed, max speed, average RPM, fuel consumption, and tyre temperature averages. Third, a **React, Tailwind CSS, and Recharts dashboard** visualizes live telemetry and race controls in real time."
>
> **Slide 3 — Live Demo (2:00):**  
> "Let's look at the live system. Our Flask backend is running on port 5000 and the React dashboard on port 5173. Right now, the header shows Backend Connected and Race Idle. When I run our simulator for 3 normal laps, it automatically starts a race session and streams telemetry packets. On screen, we immediately see live speed, RPM, gear, throttle and brake bars, four-corner tyre temperatures, Recharts history curves, and Pandas analytics updating every 1.5 seconds. Next, when I trigger the `TYRE_OVERHEATING` incident, you can see tyre temperatures climb above 105 degrees Celsius and highlight in orange."
>
> **Slide 4 — Testing, Security & DevOps Lifecycle (1:30):**  
> "Beyond features, this project demonstrates the complete DevOps lifecycle from the IBM program. We followed Agile backlog planning, Git version control, and Test-Driven Development—using **Pytest** for backend and simulator tests and **Vitest** for React component tests. For DevSecOps, we run **Bandit** for static code security and **pip-audit** for dependency vulnerabilities; upgrading Flask and Flask-Cors resolved four runtime CVEs while keeping Python 3.9.11 compatibility. For observability, the backend emits single-line structured JSON logs and exposes `/health`, `/health/live`, and Prometheus `/metrics`. Finally, we authored multi-stage Dockerfiles, Docker Compose with Prometheus and Grafana, GitHub Actions CI/CD workflows, and Kubernetes manifests—validating every YAML and JSON config cleanly."
>
> **Slide 5 — Limitations & Conclusion (0:45):**  
> "To be transparent about scope: Docker and Kubernetes tools are not installed on this local Windows machine, so container builds and cluster deployment are configured and syntax-validated rather than executed here. Also, the demo API is unauthenticated and uses single-node SQLite. For production, we would upgrade to Python 3.11+, switch to PostgreSQL, add JWT authentication, and deploy to a managed Kubernetes cluster. Thank you—I am happy to answer any questions."

---

## 3. Likely Examiner Questions & Short Answers

1. **Why did you choose motorsport?**  
   Motorsport naturally combines continuous time-series data (telemetry), strict validation, analytics, real-time visualization, and high-reliability operations—making it an ideal domain to demonstrate software engineering and DevOps end to end.

2. **What is telemetry?**  
   Telemetry is the automated measurement and transmission of live sensor data from a remote system—here, speed, RPM, gear, throttle, brake, tyre temperatures, brake temperature, and fuel level from car `APEX-01` to our backend API.

3. **Why Flask and React?**  
   Flask is lightweight, modular, and integrates directly with Python data libraries (Pandas and NumPy) and SQLAlchemy. React with Vite, Tailwind CSS, and Recharts gives us a fast, component-based UI with responsive real-time charts.

4. **What is CI/CD?**  
   Continuous Integration (CI) automatically tests, builds, and scans code on every commit or pull request. Continuous Delivery/Deployment (CD) packages and prepares verified artifacts (such as Docker images) for reliable release.

5. **What is Docker?**  
   Docker packages an application and its exact runtime dependencies into an isolated, portable container image so it runs consistently across development laptops, CI runners, and servers.

6. **What is Kubernetes?**  
   Kubernetes is a container orchestration platform that automates deploying, health-checking (readiness/liveness probes), networking (`Service`), configuring (`ConfigMap`), and managing persistent storage (`PersistentVolumeClaim`) for containerized applications.

7. **What does Prometheus do?**  
   Prometheus is a time-series monitoring system that periodically scrapes HTTP `/metrics` endpoints (our Flask API's request counts, latencies, telemetry ingestion count, and active races) and stores them for PromQL querying.

8. **What does Grafana do?**  
   Grafana connects to Prometheus as a datasource and renders interactive observability dashboards (availability, request rate, error rate, p95 latency, and telemetry ingestion rate) with visual thresholds.

9. **What is the role of GitHub Actions?**  
   GitHub Actions automates our CI/CD workflows on push and pull requests: running Pytest across Python 3.9 and 3.11, running Vitest and Vite builds, executing Bandit and `pip-audit` security scans, and validating Docker Compose and image builds.

10. **How do you test your project?**  
    We use automated tests at multiple layers: Pytest with isolated temporary SQLite databases for backend APIs, validation, analytics, observability, and simulator physics; Vitest with React Testing Library (`jsdom`) for frontend components and error states; plus live end-to-end simulator-to-backend-to-proxy runs.

11. **Is the project deployed in the cloud?**  
    No. It runs and is verified locally on Windows 11. Docker Compose, GitHub Actions, Prometheus/Grafana, and Kubernetes configurations are authored and statically validated, ready to deploy when a Docker/Kubernetes host or cloud cluster is available.

12. **Which parts are simulated?**  
    The car (`APEX-01`), race track (7 km Spa-inspired circuit), driver inputs, thermal/fuel physics, and race incidents (`TYRE_OVERHEATING`, etc.) are simulated in Python (`simulator/`). The REST API, SQLite persistence, Pandas/NumPy analytics, and React dashboard are real working software.

13. **What would you improve for production?**  
    Upgrade Python to `3.11+` to clear legacy `python-dotenv` advisories, replace SQLite with PostgreSQL for multi-replica scaling, add JWT authentication and role-based authorization, serve Flask behind Gunicorn/Waitress, and deploy to a managed Kubernetes cluster with TLS and live Prometheus/Grafana alerting.
