# Windows PowerShell Demonstration Guide — GT3 RaceOps

Follow these steps to run a complete, repeatable live demonstration on **Windows 11** using only locally verified tools (Python `3.9.11`, Node.js `v24.11.0`, and PowerShell).

---

## Before You Start (Optional Clean Database Reset)

The Flask backend preserves your SQLite database (`backend\instance\raceops.db`) across restarts and **never** deletes data automatically.

If you want to start your presentation with an empty database, stop any running Flask backend first and run:

```powershell
cd D:\B-Tech\IBM-DevOps\gt3-raceops
.\scripts\reset_demo_db.ps1
```

> **Warning:** Resetting permanently deletes all local race sessions, telemetry samples, and lap summaries stored in `backend\instance\raceops.db`. You can also pass `-Force` (`.\scripts\reset_demo_db.ps1 -Force`) to skip the confirmation prompt.

---

## Step 1: Open Project Directory & Activate Python Virtual Environment

Open **Terminal 1** (PowerShell):

```powershell
cd D:\B-Tech\IBM-DevOps\gt3-raceops
.\backend\.venv\Scripts\Activate.ps1
python --version
```
Expected output: `Python 3.9.11`

---

## Step 2: Start the Flask Backend

In **Terminal 1** (with `.venv` activated):

```powershell
python backend\run.py
```

Leave this terminal running. The backend listens on `http://127.0.0.1:5000`.

---

## Step 3: Start the React + Vite Frontend

Open **Terminal 2** (PowerShell):

```powershell
cd D:\B-Tech\IBM-DevOps\gt3-raceops\frontend
npm run dev
```

Leave this terminal running. Vite serves the dashboard on `http://127.0.0.1:5173` and proxies `/api` and `/health` requests to `http://127.0.0.1:5000`.

---

## Step 4: Open the Dashboard in Your Browser

Open `http://127.0.0.1:5173` in your browser. Verify:
- Header shows `GT3 RaceOps`, `APEX-01`, `Apex Motorsport`, `Backend: Connected • DB OK`, and `Race: IDLE`.
- Team Profile and `APEX-01` Vehicle Specifications appear at the bottom.

---

## Step 5: Run a Normal 3-Lap Race Simulation

Open **Terminal 3** (PowerShell):

```powershell
cd D:\B-Tech\IBM-DevOps\gt3-raceops
.\backend\.venv\Scripts\Activate.ps1
python simulator\run_simulator.py --laps 3 --speed 15 --incident NORMAL_RACE --finish-race --race-name "Spa 3-Lap Demo"
```

- At `--speed 15`, 3 laps (~438 seconds of simulated track time) complete in roughly **30 seconds**, giving you time to show the live dashboard updating!
- Watch the browser dashboard:
  - Race Control switches to `Race: ACTIVE` and shows live sample & lap counts.
  - Live Vehicle Telemetry updates speed, RPM, gear, throttle/brake bars, fuel, lap/time, brake temp, and 4-corner tyre temps.
  - Session Analytics updates Average Speed, Max Speed, Average RPM, Fuel Consumed, and Avg Tyre Temp.
  - Recharts Telemetry Traces plot live speed, RPM, tyre temperatures, and fuel level.
- When 3 laps finish, `--finish-race` marks the race `finished` cleanly.

---

## Step 6: Demonstrate a Tyre Overheating Incident

In **Terminal 3**, run a 2-lap overheating incident:

```powershell
python simulator\run_simulator.py --laps 2 --speed 15 --incident TYRE_OVERHEATING --finish-race --race-name "Tyre Overheat Demo"
```

Watch the **Tyre Surface Temperatures** cards and **Tyre Temperature Comparison** chart in the browser climb past `105 °C` (highlighting the tyre cards and average tyre temperature in **orange**).

*(Optional interactive control demo: pass `--interactive` to type `pause`, `resume`, `incident BRAKE_OVERHEATING`, `speed 25`, `status`, or `stop` live during a run.)*

---

## Step 7: Verify Analytics & Health via API (Optional Terminal Check)

In **Terminal 3**:

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:5000/health
Invoke-RestMethod -Uri http://127.0.0.1:5000/api/analytics/summary
```

---

## Step 8: Stop All Processes Cleanly

1. In **Terminal 3**, if the simulator is still running, press `Ctrl+C` (or wait for it to finish).
2. In **Terminal 2** (Vite frontend), press `Ctrl+C`.
3. In **Terminal 1** (Flask backend), press `Ctrl+C`.
