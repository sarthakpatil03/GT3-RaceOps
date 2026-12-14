# GT3 Telemetry Simulator (`APEX-01`)

Simulates realistic GT3 endurance race telemetry for **Apex Motorsport (`APEX-01`)** on a Spa-inspired circuit and streams JSON samples to the GT3 RaceOps Flask backend (`POST /api/telemetry`).

Built exclusively with the **Python 3.9.11 standard library** (zero external dependencies required).

---

## Module Layout

```text
simulator/
├── __init__.py
├── config.py           # SimulatorConfig & IncidentScenario definitions
├── track.py            # GT3CircuitModel (straights, braking zones, slow/medium/fast corners)
├── vehicle.py          # GT3VehicleSimulator physics, gear/RPM coupling, thermal & fuel model
├── client.py           # HTTP JSON client for Flask backend (/api/race/*, /api/telemetry)
├── cli.py              # SimulatorController, interactive command loop & argparse CLI
├── run_simulator.py    # Runnable CLI entrypoint
├── tests/
│   └── test_simulator.py
└── README.md
```

---

## Setup (Windows 11, Python 3.9.11)

1. Start the Flask backend in terminal 1:
   ```powershell
   backend\.venv\Scripts\python.exe backend\run.py
   ```
2. Run the simulator from the repository root in terminal 2:
   ```powershell
   backend\.venv\Scripts\python.exe simulator\run_simulator.py --laps 3 --speed 20
   ```
   *(Any Python 3.9.11 interpreter works because the simulator uses only the Python standard library.)*

---

## CLI Options

| Flag | Default | Description |
| :--- | :--- | :--- |
| `--backend-url` | `http://127.0.0.1:5000` | Target Flask backend URL |
| `--race-name` | `Apex GT3 Endurance Simulation` | Race name if auto-starting a session |
| `--track-name` | `Circuit de Spa-Francorchamps` | Track name metadata |
| `--laps` | `3` | Number of completed laps before stopping |
| `--speed` | `10.0` | Simulation speed multiplier (`1.0` = real-time, `20.0` = 20x faster, `0` = max speed without delay) |
| `--incident` | `NORMAL_RACE` | Incident scenario (`NORMAL_RACE`, `TYRE_OVERHEATING`, `BRAKE_OVERHEATING`, `LOW_FUEL`, `PERFORMANCE_DEGRADATION`) |
| `--fuel` | `105.0` | Initial fuel load in litres `(0, 120]` |
| `--seed` | `None` | Optional random seed for deterministic runs |
| `--no-auto-start` | `False` | Require an already-active race on the backend instead of auto-starting one |
| `--finish-race` | `False` | Call `POST /api/race/finish` when target laps complete |
| `--interactive` | `False` | Enable live stdin control commands |
| `--wait-for-start` | `False` | With `--interactive`, wait for `start` before emitting ticks |

---

## Interactive Controls (`--interactive`)

While running with `--interactive`, type any command and press **Enter**:

- `start` — Start simulation ticks (when `--wait-for-start` is used)
- `pause` — Pause telemetry emission
- `resume` — Resume telemetry emission
- `stop` — Stop simulator cleanly and print summary
- `incident <SCENARIO>` — Switch scenario live (`NORMAL_RACE`, `TYRE_OVERHEATING`, `BRAKE_OVERHEATING`, `LOW_FUEL`, `PERFORMANCE_DEGRADATION`)
- `speed <MULTIPLIER>` — Change simulation speed live (e.g. `speed 25` or `speed 1`)
- `laps <N>` — Update target lap count
- `status` — Print live telemetry, lap progress, and sent/failed counts
- `help` — Show command summary

---

## Incident Scenarios

| Scenario | Simulated Behavior |
| :--- | :--- |
| `NORMAL_RACE` | Balanced GT3 tyre temps (~82–96 °C), brake temps (~300–650 °C), and normal fuel burn (~2.4–2.8 L/lap). |
| `TYRE_OVERHEATING` | Higher lateral heat generation and reduced cooling; tyre temps climb past `105 °C`. |
| `BRAKE_OVERHEATING` | Increased brake thermal load and reduced airflow cooling; brake temp climbs past `720 °C`. |
| `LOW_FUEL` | Starts at `<= 13.5 L` with higher burn rate so fuel drops into critical low-fuel levels. |
| `PERFORMANCE_DEGRADATION` | Reduced engine power/throttle cap and lower RPM/top speed, increasing lap times. |

---

## Example Output

```text
[API] Connected to race #1 ('Apex GT3 Endurance Simulation', status=active)
[SIM] Started APEX-01 | target_laps=3 | speed=20.0x | incident=NORMAL_RACE
[LAP 1] Completed in 135.0s | avg_speed=186.68 km/h | fuel=102.078 L
[LAP 2] Completed in 137.0s | avg_speed=183.99 km/h | fuel=99.139 L
[LAP 3] Completed in 136.0s | avg_speed=184.99 km/h | fuel=96.208 L
[SIM] Completed target 3 lap(s).
[SUMMARY] {'controller_state': 'COMPLETED', 'incident': 'NORMAL_RACE', 'simulation_speed': 20.0, 'target_laps': 3, 'completed_laps': 3, 'current_lap': 4, 'sent_count': 408, 'failed_count': 0, 'last_error': None}
```

---

## Running Simulator Tests

```powershell
backend\.venv\Scripts\pytest.exe -v simulator\tests
```
