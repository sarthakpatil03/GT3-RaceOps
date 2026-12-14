"""Tests for safe simulator subprocess management and /api/simulation/* endpoints."""

import io
import time

from app.services.simulation_service import SimulationManager


class _FakeStdin:
    """In-memory stdin recorder for simulated subprocess control commands."""

    def __init__(self, on_stop=None) -> None:
        self.commands = []
        self._on_stop = on_stop

    def write(self, data: str) -> int:
        self.commands.append(data)
        if data.strip() == "stop" and self._on_stop:
            self._on_stop()
        return len(data)

    def flush(self) -> None:
        return None


class _FakeProcess:
    """Controllable fake Popen process for deterministic subprocess testing."""

    def __init__(self, stdout_lines=None, exit_code: int = 0, stay_alive: bool = False) -> None:
        self.pid = 42424
        self._exit_code = exit_code
        self._stay_alive = stay_alive
        self._terminated = False
        self.stdin = _FakeStdin(on_stop=self._release)
        lines = stdout_lines if stdout_lines is not None else []
        self.stdout = self._iter_lines(lines) if stay_alive else io.StringIO("\n".join(lines) + ("\n" if lines else ""))

    def _iter_lines(self, initial_lines):
        for line in initial_lines:
            yield line + "\n"
        while self._stay_alive and not self._terminated:
            time.sleep(0.02)

    def _release(self) -> None:
        self._stay_alive = False
        self._terminated = True

    def poll(self):
        return None if (self._stay_alive and not self._terminated) else self._exit_code

    def wait(self, timeout=None):
        deadline = time.time() + (timeout or 2.0)
        while self._stay_alive and not self._terminated and time.time() < deadline:
            time.sleep(0.02)
        if self._stay_alive and not self._terminated:
            raise TimeoutError("Fake process still running")
        return self._exit_code

    def terminate(self) -> None:
        self._terminated = True
        self._stay_alive = False

    def kill(self) -> None:
        self._terminated = True
        self._stay_alive = False


def test_simulation_status_initially_idle(client):
    """GET /api/simulation/status returns IDLE and supported control flags."""
    resp = client.get("/api/simulation/status")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["status"] == "IDLE"
    assert data["running"] is False
    assert data["supported_controls"] == {
        "start": True,
        "pause": False,
        "resume": False,
        "stop": False,
    }


def test_valid_simulation_start_allowlisted_args_and_completion(app, client):
    """POST /api/simulation/start uses fixed allowlisted args and parses completion summary."""
    captured_cmds = []
    lines = [
        "[API] Connected to race #1 ('Spa Demo', status=active)",
        "[SIM] Started APEX-01 | target_laps=2 | speed=15.0x | incident=TYRE_OVERHEATING",
        "[LAP 1] Completed in 146.0s | avg_speed=172.6 km/h | fuel=102.2 L",
        "[LAP 2] Completed in 148.0s | avg_speed=170.7 km/h | fuel=99.4 L",
        "[SIM] Completed target 2 lap(s).",
        "[SUMMARY] {'controller_state': 'COMPLETED', 'completed_laps': 2, 'sent_count': 294, 'failed_count': 0}",
    ]

    def _factory(cmd):
        captured_cmds.append(cmd)
        return _FakeProcess(stdout_lines=lines, exit_code=0, stay_alive=False)

    app.extensions["simulation_manager"] = SimulationManager(app=app, process_factory=_factory)

    resp = client.post(
        "/api/simulation/start",
        json={
            "race_name": "Spa Demo",
            "laps": 2,
            "speed": 15,
            "incident": "TYRE_OVERHEATING",
            "finish_race": True,
        },
    )
    assert resp.status_code == 202
    assert len(captured_cmds) == 1
    cmd = captured_cmds[0]
    assert "run_simulator.py" in cmd[2]
    assert "--laps" in cmd and "2" in cmd
    assert "--incident" in cmd and "TYRE_OVERHEATING" in cmd
    assert "--interactive" in cmd
    assert "--finish-race" in cmd

    # Allow monitor thread to finish reading stdout
    time.sleep(0.1)
    status_resp = client.get("/api/simulation/status")
    assert status_resp.status_code == 200
    status_data = status_resp.get_json()
    assert status_data["status"] == "COMPLETED"
    assert status_data["metrics"]["completed_laps"] == 2
    assert status_data["metrics"]["sent_count"] == 294
    assert status_data["last_result"]["exit_code"] == 0
    assert len(status_data["logs"]) == len(lines)


def test_simulation_validation_rejects_invalid_inputs(client):
    """POST /api/simulation/start rejects invalid scenarios, laps, speeds, names, and JSON."""
    # Malformed JSON
    assert (
        client.post("/api/simulation/start", data="{bad", content_type="application/json").status_code
        == 400
    )
    # Invalid scenario
    bad_incident = client.post("/api/simulation/start", json={"incident": "NITRO_BOOST"})
    assert bad_incident.status_code == 400
    assert "Allowed values" in bad_incident.get_json()["error"]

    # Invalid lap counts
    for invalid_laps in (0, 51, True, "3", 2.5):
        assert client.post("/api/simulation/start", json={"laps": invalid_laps}).status_code == 400

    # Invalid speeds
    for invalid_speed in (-1, 101, True, "fast"):
        assert client.post("/api/simulation/start", json={"speed": invalid_speed}).status_code == 400

    # Invalid race_name
    assert client.post("/api/simulation/start", json={"race_name": "   "}).status_code == 400
    assert client.post("/api/simulation/start", json={"race_name": "X" * 121}).status_code == 400
    assert client.post("/api/simulation/start", json={"race_name": "Bad\nName"}).status_code == 400


def test_duplicate_start_and_pause_resume_stop_controls(app, client):
    """Verify duplicate start rejection and pause/resume/stop stdin command flow."""
    fake_proc = _FakeProcess(
        stdout_lines=["[SIM] Started APEX-01 | target_laps=3 | speed=15.0x | incident=NORMAL_RACE"],
        exit_code=0,
        stay_alive=True,
    )
    app.extensions["simulation_manager"] = SimulationManager(
        app=app,
        process_factory=lambda _cmd: fake_proc,
    )

    start_resp = client.post("/api/simulation/start", json={"laps": 3, "speed": 15})
    assert start_resp.status_code == 202

    # Duplicate start must be rejected with 409 Conflict
    dup_resp = client.post("/api/simulation/start", json={"laps": 3, "speed": 15})
    assert dup_resp.status_code == 409

    # Resume when already RUNNING -> 409
    assert client.post("/api/simulation/resume").status_code == 409

    # Pause -> 200 and sends 'pause\n'
    pause_resp = client.post("/api/simulation/pause")
    assert pause_resp.status_code == 200
    assert pause_resp.get_json()["simulation"]["status"] == "PAUSED"
    assert "pause\n" in fake_proc.stdin.commands

    # Duplicate pause -> 409
    assert client.post("/api/simulation/pause").status_code == 409

    # Resume -> 200 and sends 'resume\n'
    resume_resp = client.post("/api/simulation/resume")
    assert resume_resp.status_code == 200
    assert resume_resp.get_json()["simulation"]["status"] == "RUNNING"
    assert "resume\n" in fake_proc.stdin.commands

    # Stop -> 200 and sends 'stop\n'
    stop_resp = client.post("/api/simulation/stop")
    assert stop_resp.status_code == 200
    assert stop_resp.get_json()["simulation"]["status"] == "STOPPED"
    assert "stop\n" in fake_proc.stdin.commands

    # Stopping again when idle -> 409
    assert client.post("/api/simulation/stop").status_code == 409


def test_simulation_launch_failure_and_abnormal_exit(app, client):
    """Verify process spawn failure and non-zero subprocess exit are reported as FAILED."""
    def _failing_factory(_cmd):
        raise OSError("Executable permission denied")

    app.extensions["simulation_manager"] = SimulationManager(app=app, process_factory=_failing_factory)
    fail_resp = client.post("/api/simulation/start", json={})
    assert fail_resp.status_code == 500
    status_after_launch_err = client.get("/api/simulation/status").get_json()
    assert status_after_launch_err["status"] == "FAILED"
    assert "Executable permission denied" in status_after_launch_err["error"]

    # Non-zero exit during run
    crash_proc = _FakeProcess(
        stdout_lines=["[ERROR] Unable to initialize race on backend: Connection refused"],
        exit_code=1,
        stay_alive=False,
    )
    app.extensions["simulation_manager"] = SimulationManager(
        app=app,
        process_factory=lambda _cmd: crash_proc,
    )
    assert client.post("/api/simulation/start", json={}).status_code == 202
    time.sleep(0.1)

    crash_status = client.get("/api/simulation/status").get_json()
    assert crash_status["status"] == "FAILED"
    assert "Connection refused" in crash_status["error"]
    assert crash_status["last_result"]["exit_code"] == 1
