"""Managed subprocess service for running and controlling the APEX-01 simulator."""

import ast
import math
import os
import re
import subprocess
import sys
import threading
import time
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Deque, Dict, List, Optional

from flask import Flask

from app.extensions import db
from app.models.lap import Lap
from app.models.telemetry import Telemetry

REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent
SIMULATOR_SCRIPT = REPO_ROOT / "simulator" / "run_simulator.py"

ALLOWED_SCENARIOS = (
    "NORMAL_RACE",
    "TYRE_OVERHEATING",
    "BRAKE_OVERHEATING",
    "LOW_FUEL",
    "PERFORMANCE_DEGRADATION",
)

ACTIVE_SIM_STATES = ("STARTING", "RUNNING", "PAUSED")

_RACE_CONNECTED_RE = re.compile(r"\[API\] Connected to race #(\d+)")
_LAP_COMPLETED_RE = re.compile(r"\[LAP (\d+)\]")
_SUMMARY_RE = re.compile(r"\[SUMMARY\] (\{.*\})")


class SimulationValidationError(ValueError):
    """Raised when simulation launch parameters fail validation."""


class SimulationConflictError(RuntimeError):
    """Raised when a simulation control conflicts with the current state."""


def validate_simulation_config(payload: Any) -> Dict[str, Any]:
    """Validate and normalize simulation start parameters using strict allowlists."""
    if payload is None:
        payload = {}
    if not isinstance(payload, dict):
        raise SimulationValidationError("Request body must be a JSON object.")

    raw_name = payload.get("race_name", "Apex GT3 Endurance Simulation")
    if not isinstance(raw_name, str) or not raw_name.strip():
        raise SimulationValidationError("'race_name' must be a non-empty string.")
    race_name = raw_name.strip()
    if len(race_name) > 120:
        raise SimulationValidationError("'race_name' must not exceed 120 characters.")
    if any(ord(ch) < 32 for ch in race_name):
        raise SimulationValidationError("'race_name' contains invalid control characters.")

    raw_laps = payload.get("laps", 3)
    if isinstance(raw_laps, bool) or not isinstance(raw_laps, int):
        raise SimulationValidationError("'laps' must be an integer between 1 and 50.")
    if raw_laps < 1 or raw_laps > 50:
        raise SimulationValidationError("'laps' must be between 1 and 50.")

    raw_speed = payload.get("speed", 15.0)
    if isinstance(raw_speed, bool) or not isinstance(raw_speed, (int, float)):
        raise SimulationValidationError("'speed' must be a number between 0 and 100.")
    speed = float(raw_speed)
    if math.isnan(speed) or math.isinf(speed) or speed < 0.0 or speed > 100.0:
        raise SimulationValidationError("'speed' must be a finite number between 0 and 100.")

    raw_incident = payload.get("incident", "NORMAL_RACE")
    if not isinstance(raw_incident, str):
        raise SimulationValidationError(
            f"'incident' must be one of {ALLOWED_SCENARIOS}."
        )
    incident = raw_incident.strip().upper()
    if incident not in ALLOWED_SCENARIOS:
        raise SimulationValidationError(
            f"Unsupported incident '{raw_incident}'. Allowed values: {', '.join(ALLOWED_SCENARIOS)}."
        )

    raw_finish = payload.get("finish_race", True)
    if not isinstance(raw_finish, bool):
        raise SimulationValidationError("'finish_race' must be a boolean.")

    return {
        "race_name": race_name,
        "laps": raw_laps,
        "speed": speed,
        "incident": incident,
        "finish_race": raw_finish,
    }


def _default_process_factory(cmd: List[str]) -> subprocess.Popen:
    """Spawn the simulator subprocess safely without shell=True."""
    return subprocess.Popen(
        cmd,
        cwd=str(REPO_ROOT),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        shell=False,
    )


class SimulationManager:
    """Thread-safe lifecycle manager for a single APEX-01 simulator subprocess."""

    def __init__(
        self,
        app: Flask,
        backend_url: Optional[str] = None,
        process_factory: Optional[Callable[[List[str]], Any]] = None,
    ) -> None:
        self._app = app
        self._backend_url = backend_url or f"http://127.0.0.1:{os.environ.get('PORT', '5000')}"
        self._process_factory = process_factory or _default_process_factory
        self._lock = threading.Lock()

        self._process: Optional[Any] = None
        self._reader_thread: Optional[threading.Thread] = None
        self._status: str = "IDLE"
        self._config: Optional[Dict[str, Any]] = None
        self._logs: Deque[str] = deque(maxlen=250)
        self._error: Optional[str] = None
        self._last_result: Optional[Dict[str, Any]] = None
        self._race_id: Optional[int] = None
        self._completed_laps: int = 0
        self._current_lap: Optional[int] = None
        self._started_at: Optional[str] = None
        self._ended_at: Optional[str] = None
        self._stop_requested: bool = False

    def _build_command(self, config: Dict[str, Any]) -> List[str]:
        """Build an allowlisted argument list for simulator/run_simulator.py."""
        cmd = [
            sys.executable,
            "-u",
            str(SIMULATOR_SCRIPT),
            "--backend-url",
            self._backend_url,
            "--race-name",
            config["race_name"],
            "--laps",
            str(config["laps"]),
            "--speed",
            str(config["speed"]),
            "--incident",
            config["incident"],
            "--interactive",
        ]
        if config["finish_race"]:
            cmd.append("--finish-race")
        return cmd

    def start(self, payload: Any) -> Dict[str, Any]:
        """Validate config and launch the managed simulator subprocess."""
        config = validate_simulation_config(payload)
        if not SIMULATOR_SCRIPT.exists():
            raise FileNotFoundError(f"Simulator entrypoint not found: {SIMULATOR_SCRIPT}")

        cmd = self._build_command(config)

        with self._lock:
            if self._process is not None and self._process.poll() is None:
                raise SimulationConflictError(
                    "A simulation process is already running. Stop it before starting another."
                )

            self._logs.clear()
            self._error = None
            self._last_result = None
            self._race_id = None
            self._completed_laps = 0
            self._current_lap = 1
            self._ended_at = None
            self._stop_requested = False
            self._config = config
            self._status = "STARTING"
            self._started_at = datetime.now(timezone.utc).isoformat()

            try:
                proc = self._process_factory(cmd)
            except Exception as exc:
                self._status = "FAILED"
                self._error = f"Failed to launch simulator process: {exc}"
                self._ended_at = datetime.now(timezone.utc).isoformat()
                self._app.logger.error(
                    "Simulator process launch failed",
                    extra={"event": "simulation_launch_failed", "error": str(exc)},
                )
                raise RuntimeError(self._error) from exc

            self._process = proc
            self._status = "RUNNING"
            self._reader_thread = threading.Thread(
                target=self._monitor_process,
                args=(proc,),
                daemon=True,
            )
            self._reader_thread.start()

            self._app.logger.info(
                "Simulator subprocess started",
                extra={
                    "event": "simulation_started",
                    "pid": getattr(proc, "pid", None),
                    "incident": config["incident"],
                    "laps": config["laps"],
                    "speed": config["speed"],
                },
            )
            return self._snapshot_locked()

    def _send_stdin_command(self, command: str) -> None:
        """Write an allowlisted control command to the active simulator's stdin pipe."""
        proc = self._process
        if proc is None or proc.poll() is not None or proc.stdin is None:
            raise SimulationConflictError("Simulation process is not accepting commands.")
        try:
            proc.stdin.write(f"{command}\n")
            proc.stdin.flush()
        except OSError as exc:
            raise RuntimeError(f"Failed to send '{command}' to simulator: {exc}") from exc

    def pause(self) -> Dict[str, Any]:
        """Pause a running simulation."""
        with self._lock:
            if self._process is None or self._process.poll() is not None:
                raise SimulationConflictError("No active simulation is running.")
            if self._status == "PAUSED":
                raise SimulationConflictError("Simulation is already paused.")
            if self._status != "RUNNING":
                raise SimulationConflictError(f"Cannot pause simulation in state '{self._status}'.")

            self._send_stdin_command("pause")
            self._status = "PAUSED"
            return self._snapshot_locked()

    def resume(self) -> Dict[str, Any]:
        """Resume a paused simulation."""
        with self._lock:
            if self._process is None or self._process.poll() is not None:
                raise SimulationConflictError("No active simulation is running.")
            if self._status != "PAUSED":
                raise SimulationConflictError("Simulation is not paused.")

            self._send_stdin_command("resume")
            self._status = "RUNNING"
            return self._snapshot_locked()

    def stop(self) -> Dict[str, Any]:
        """Stop an active or paused simulation gracefully, terminating if unresponsive."""
        with self._lock:
            if self._process is None or self._process.poll() is not None:
                raise SimulationConflictError("No active simulation to stop.")

            proc = self._process
            self._stop_requested = True
            try:
                self._send_stdin_command("stop")
            except RuntimeError:
                pass

        # Wait briefly outside lock so stdout reader can drain [SUMMARY]
        try:
            proc.wait(timeout=3.0)
        except Exception:
            try:
                proc.terminate()
                proc.wait(timeout=2.0)
            except Exception:
                proc.kill()

        with self._lock:
            self._status = "STOPPED"
            if self._ended_at is None:
                self._ended_at = datetime.now(timezone.utc).isoformat()
            return self._snapshot_locked()

    def get_status(self) -> Dict[str, Any]:
        """Return current simulation status, metrics, logs, and last result."""
        with self._lock:
            return self._snapshot_locked()

    def _query_db_progress(self, race_id: Optional[int]) -> Dict[str, Optional[int]]:
        """Read live telemetry sample count and lap number from SQLite for this race."""
        if race_id is None:
            return {"telemetry_samples": None, "current_lap": None}
        try:
            with self._app.app_context():
                sample_count = db.session.query(Telemetry).filter_by(race_id=race_id).count()
                latest_lap = (
                    db.session.query(Lap)
                    .filter_by(race_id=race_id)
                    .order_by(Lap.lap_number.desc())
                    .first()
                )
                return {
                    "telemetry_samples": int(sample_count),
                    "current_lap": int(latest_lap.lap_number) if latest_lap else None,
                }
        except Exception:
            return {"telemetry_samples": None, "current_lap": None}

    def _snapshot_locked(self) -> Dict[str, Any]:
        """Build JSON-serializable simulation status snapshot (caller holds self._lock)."""
        proc = self._process
        is_alive = proc is not None and proc.poll() is None

        db_progress = self._query_db_progress(self._race_id)
        telemetry_samples = db_progress["telemetry_samples"]
        if telemetry_samples is None and self._last_result:
            telemetry_samples = self._last_result.get("sent_count")

        current_lap = db_progress["current_lap"] or self._current_lap
        if self._last_result and self._last_result.get("completed_laps") is not None:
            completed_laps = self._last_result.get("completed_laps")
        else:
            completed_laps = self._completed_laps

        return {
            "status": self._status,
            "running": is_alive,
            "pid": getattr(proc, "pid", None) if is_alive else None,
            "race_id": self._race_id,
            "config": self._config,
            "supported_controls": {
                "start": not is_alive,
                "pause": is_alive and self._status == "RUNNING",
                "resume": is_alive and self._status == "PAUSED",
                "stop": is_alive,
            },
            "metrics": {
                "current_lap": current_lap,
                "completed_laps": completed_laps,
                "telemetry_samples": telemetry_samples if telemetry_samples is not None else 0,
                "sent_count": self._last_result.get("sent_count") if self._last_result else telemetry_samples,
                "failed_count": self._last_result.get("failed_count") if self._last_result else 0,
            },
            "logs": list(self._logs),
            "error": self._error,
            "last_result": self._last_result,
            "started_at": self._started_at,
            "ended_at": self._ended_at,
        }

    def _parse_output_line(self, line: str) -> None:
        """Extract structured state updates from simulator stdout lines."""
        race_match = _RACE_CONNECTED_RE.search(line)
        if race_match:
            self._race_id = int(race_match.group(1))
            return

        if "[SIM] Paused." in line:
            self._status = "PAUSED"
            return

        if "[SIM] Resumed." in line:
            self._status = "RUNNING"
            return

        lap_match = _LAP_COMPLETED_RE.search(line)
        if lap_match:
            lap_num = int(lap_match.group(1))
            self._completed_laps = max(self._completed_laps, lap_num)
            self._current_lap = lap_num + 1
            return

        summary_match = _SUMMARY_RE.search(line)
        if summary_match:
            try:
                parsed = ast.literal_eval(summary_match.group(1))
                if isinstance(parsed, dict):
                    self._last_result = parsed
            except (ValueError, SyntaxError):
                pass
            return

        if line.startswith("[ERROR]"):
            self._error = line

    def _monitor_process(self, proc: Any) -> None:
        """Read subprocess stdout until termination and update final lifecycle status."""
        try:
            if proc.stdout is not None:
                for raw_line in proc.stdout:
                    line = raw_line.rstrip("\r\n")
                    if not line:
                        continue
                    with self._lock:
                        self._logs.append(line)
                        self._parse_output_line(line)
        except Exception as exc:
            with self._lock:
                self._error = f"Error reading simulator output: {exc}"
        finally:
            exit_code = proc.wait()
            with self._lock:
                self._ended_at = datetime.now(timezone.utc).isoformat()
                if self._last_result is not None:
                    self._last_result["exit_code"] = exit_code
                else:
                    self._last_result = {"exit_code": exit_code}

                if self._stop_requested:
                    self._status = "STOPPED"
                elif exit_code == 0 and (
                    not isinstance(self._last_result, dict)
                    or self._last_result.get("failed_count", 0) == 0
                ):
                    self._status = "COMPLETED"
                else:
                    self._status = "FAILED"
                    if not self._error:
                        tail = self._logs[-1] if self._logs else f"Process exited with code {exit_code}."
                        self._error = f"Simulation exited abnormally (code {exit_code}): {tail}"

                self._app.logger.info(
                    "Simulator subprocess finished",
                    extra={
                        "event": "simulation_finished",
                        "status": self._status,
                        "exit_code": exit_code,
                        "race_id": self._race_id,
                    },
                )

    def shutdown(self) -> None:
        """Terminate any active simulator subprocess on server shutdown."""
        with self._lock:
            proc = self._process
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=2.0)
            except Exception as exc:
                self._app.logger.warning(
                    "Failed to terminate simulator subprocess cleanly",
                    extra={"event": "simulation_shutdown_error", "error": str(exc)},
                )
                try:
                    proc.kill()
                except Exception as kill_exc:
                    self._app.logger.warning(
                        "Failed to kill simulator subprocess",
                        extra={"event": "simulation_kill_error", "error": str(kill_exc)},
                    )
