"""Command-line interface and runtime controller for the APEX-01 simulator."""

import argparse
import queue
import sys
import threading
import time
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

from simulator.client import BackendApiError, RaceOpsApiClient
from simulator.config import IncidentScenario, SimulatorConfig
from simulator.vehicle import GT3VehicleSimulator


class ControllerState(str, Enum):
    """Lifecycle states of the simulator controller."""

    IDLE = "IDLE"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    STOPPED = "STOPPED"
    COMPLETED = "COMPLETED"


class SimulatorController:
    """Coordinates simulation ticks, live controls, and backend submissions."""

    def __init__(
        self,
        config: SimulatorConfig,
        api_client: Optional[RaceOpsApiClient] = None,
        output_fn: Callable[[str], None] = print,
        max_consecutive_errors: int = 5,
    ) -> None:
        self.config = config
        self.config.validate()
        self.vehicle = GT3VehicleSimulator(config=self.config)
        self.client = api_client or RaceOpsApiClient(
            base_url=self.config.backend_url,
            timeout=self.config.request_timeout_seconds,
        )
        self.output_fn = output_fn
        self.max_consecutive_errors = max_consecutive_errors

        self.state: ControllerState = ControllerState.IDLE
        self.sent_count: int = 0
        self.failed_count: int = 0
        self.failed_submissions: List[Dict[str, Any]] = []
        self.consecutive_errors: int = 0
        self.last_error: Optional[str] = None
        self.active_race: Optional[Dict[str, Any]] = None
        self._lock = threading.Lock()

    def start(self) -> None:
        """Start or resume simulation execution."""
        with self._lock:
            if self.state in (ControllerState.IDLE, ControllerState.PAUSED):
                self.state = ControllerState.RUNNING
                self.output_fn(
                    f"[SIM] Started APEX-01 | target_laps={self.config.total_laps} | "
                    f"speed={self.config.simulation_speed}x | incident={self.config.incident.value}"
                )

    def pause(self) -> None:
        """Pause simulation ticks."""
        with self._lock:
            if self.state == ControllerState.RUNNING:
                self.state = ControllerState.PAUSED
                self.output_fn("[SIM] Paused.")

    def resume(self) -> None:
        """Resume simulation ticks from paused state."""
        with self._lock:
            if self.state == ControllerState.PAUSED:
                self.state = ControllerState.RUNNING
                self.output_fn("[SIM] Resumed.")

    def stop(self) -> None:
        """Stop simulation loop cleanly."""
        with self._lock:
            if self.state not in (ControllerState.STOPPED, ControllerState.COMPLETED):
                self.state = ControllerState.STOPPED
                self.output_fn("[SIM] Stopping simulator...")

    def set_incident(self, scenario: IncidentScenario) -> None:
        """Switch active incident scenario."""
        with self._lock:
            self.vehicle.set_incident(scenario)
            self.output_fn(f"[SIM] Incident scenario set to {scenario.value}")

    def set_simulation_speed(self, multiplier: float) -> None:
        """Update simulation speed multiplier (>= 0)."""
        if multiplier < 0.0:
            raise ValueError("Simulation speed must be >= 0.")
        with self._lock:
            self.config.simulation_speed = multiplier
            self.output_fn(f"[SIM] Simulation speed set to {multiplier}x")

    def set_total_laps(self, laps: int) -> None:
        """Update target total laps (>= 1)."""
        if laps < 1:
            raise ValueError("Total laps must be >= 1.")
        with self._lock:
            self.config.total_laps = laps
            self.output_fn(f"[SIM] Target laps set to {laps}")

    def get_status(self) -> Dict[str, Any]:
        """Return a snapshot of controller and vehicle state."""
        with self._lock:
            s = self.vehicle.state
            return {
                "controller_state": self.state.value,
                "incident": self.config.incident.value,
                "simulation_speed": self.config.simulation_speed,
                "target_laps": self.config.total_laps,
                "completed_laps": len(self.vehicle.completed_laps),
                "current_lap": s.lap_number,
                "speed_kmh": s.speed_kmh,
                "rpm": s.rpm,
                "gear": s.gear,
                "fuel_litres": s.fuel_litres,
                "brake_temp": s.brake_temp,
                "front_right_tyre_temp": s.front_right_tyre_temp,
                "sent_count": self.sent_count,
                "failed_count": self.failed_count,
                "last_error": self.last_error,
            }

    def handle_command(self, raw_cmd: str) -> None:
        """Parse and execute a single interactive CLI command."""
        parts = raw_cmd.strip().split()
        if not parts:
            return
        cmd = parts[0].lower()

        try:
            if cmd == "start":
                self.start()
            elif cmd == "pause":
                self.pause()
            elif cmd == "resume":
                self.resume()
            elif cmd == "stop":
                self.stop()
            elif cmd == "status":
                self.output_fn(f"[STATUS] {self.get_status()}")
            elif cmd == "incident" and len(parts) == 2:
                scenario = IncidentScenario(parts[1].upper())
                self.set_incident(scenario)
            elif cmd == "speed" and len(parts) == 2:
                self.set_simulation_speed(float(parts[1]))
            elif cmd == "laps" and len(parts) == 2:
                self.set_total_laps(int(parts[1]))
            elif cmd == "help":
                self.output_fn(
                    "[HELP] Commands: start | pause | resume | stop | status | "
                    "incident <NORMAL_RACE|TYRE_OVERHEATING|BRAKE_OVERHEATING|LOW_FUEL|PERFORMANCE_DEGRADATION> | "
                    "speed <multiplier> | laps <count>"
                )
            else:
                self.output_fn(f"[WARN] Unknown or malformed command: '{raw_cmd}'. Type 'help'.")
        except ValueError as exc:
            self.output_fn(f"[WARN] Invalid command argument: {exc}")

    def _sleep_interval(self) -> float:
        if self.config.simulation_speed <= 0.0:
            return 0.0
        return self.config.tick_seconds / self.config.simulation_speed

    def run(self, interactive: bool = False, start_immediately: bool = True) -> Dict[str, Any]:
        """Run the simulation loop until target laps complete or stopped."""
        try:
            self.active_race = self.client.ensure_active_race(
                name=self.config.race_name,
                track_name=self.config.track_name,
                auto_start=self.config.auto_start_race,
            )
            self.output_fn(
                f"[API] Connected to race #{self.active_race.get('id')} "
                f"('{self.active_race.get('name')}', status={self.active_race.get('status')})"
            )
        except BackendApiError as exc:
            self.last_error = str(exc)
            self.output_fn(f"[ERROR] Unable to initialize race on backend: {exc}")
            self.state = ControllerState.STOPPED
            return self.get_status()

        cmd_queue: "queue.Queue[str]" = queue.Queue()
        if interactive:
            self.output_fn(
                "[CLI] Interactive mode enabled. Commands: start, pause, resume, stop, "
                "status, incident <NAME>, speed <X>, laps <N>, help"
            )
            reader = threading.Thread(
                target=_stdin_reader_loop,
                args=(cmd_queue,),
                daemon=True,
            )
            reader.start()

        if start_immediately:
            self.start()

        try:
            while self.state not in (ControllerState.STOPPED, ControllerState.COMPLETED):
                while not cmd_queue.empty():
                    self.handle_command(cmd_queue.get_nowait())

                if self.state in (ControllerState.IDLE, ControllerState.PAUSED):
                    time.sleep(0.1)
                    continue

                if self.state == ControllerState.STOPPED:
                    break

                prev_completed = len(self.vehicle.completed_laps)
                payload = self.vehicle.step(self.config.tick_seconds)

                try:
                    self.client.send_telemetry(payload)
                    self.sent_count += 1
                    self.consecutive_errors = 0
                except BackendApiError as exc:
                    self.failed_count += 1
                    self.consecutive_errors += 1
                    self.last_error = str(exc)
                    self.failed_submissions.append({"payload": payload, "error": str(exc)})
                    self.output_fn(
                        f"[ERROR] Failed telemetry submission #{self.failed_count} "
                        f"(lap={payload['lap_number']}): {exc}"
                    )
                    if self.consecutive_errors >= self.max_consecutive_errors:
                        self.output_fn(
                            f"[ERROR] Stopping after {self.consecutive_errors} consecutive backend errors."
                        )
                        self.state = ControllerState.STOPPED
                        break

                new_completed = len(self.vehicle.completed_laps)
                if new_completed > prev_completed:
                    lap_info = self.vehicle.completed_laps[-1]
                    self.output_fn(
                        f"[LAP {lap_info['lap_number']}] Completed in {lap_info['lap_time_seconds']}s | "
                        f"avg_speed={lap_info['avg_speed_kmh']} km/h | "
                        f"fuel={lap_info['fuel_remaining_litres']} L"
                    )

                if new_completed >= self.config.total_laps:
                    self.state = ControllerState.COMPLETED
                    self.output_fn(f"[SIM] Completed target {self.config.total_laps} lap(s).")
                    break

                delay = self._sleep_interval()
                if delay > 0.0:
                    time.sleep(delay)
        except KeyboardInterrupt:
            self.stop()

        if self.config.finish_race_on_complete and self.state == ControllerState.COMPLETED:
            try:
                self.client.finish_race()
                self.output_fn("[API] Active race marked as finished.")
            except BackendApiError as exc:
                self.last_error = str(exc)
                self.output_fn(f"[ERROR] Could not finish race on backend: {exc}")

        return self.get_status()


def _stdin_reader_loop(cmd_queue: "queue.Queue[str]") -> None:
    """Read lines from stdin safely on Windows/Linux without blocking simulation ticks."""
    while True:
        try:
            line = sys.stdin.readline()
            if not line:
                break
            cmd_queue.put(line.strip())
        except Exception:
            break


def build_arg_parser() -> argparse.ArgumentParser:
    """Build CLI argument parser for the APEX-01 simulator."""
    parser = argparse.ArgumentParser(
        prog="gt3-simulator",
        description="GT3 RaceOps Telemetry Simulator for Apex Motorsport (APEX-01)",
    )
    parser.add_argument("--backend-url", default="http://127.0.0.1:5000", help="Flask backend base URL")
    parser.add_argument("--race-name", default="Apex GT3 Endurance Simulation", help="Race session name")
    parser.add_argument("--track-name", default="Circuit de Spa-Francorchamps", help="Track name")
    parser.add_argument("--laps", type=int, default=3, help="Number of laps to simulate (default: 3)")
    parser.add_argument(
        "--speed",
        type=float,
        default=10.0,
        help="Simulation speed multiplier, e.g. 1.0 real-time, 20.0 fast, 0 no delay (default: 10.0)",
    )
    parser.add_argument(
        "--incident",
        type=str,
        default=IncidentScenario.NORMAL_RACE.value,
        choices=[s.value for s in IncidentScenario],
        help="Incident scenario to simulate",
    )
    parser.add_argument("--fuel", type=float, default=105.0, help="Initial fuel in litres (0, 120]")
    parser.add_argument("--seed", type=int, default=None, help="Optional random seed for repeatability")
    parser.add_argument(
        "--no-auto-start",
        action="store_true",
        help="Require an already-active race on backend instead of calling POST /api/race/start",
    )
    parser.add_argument(
        "--finish-race",
        action="store_true",
        help="Call POST /api/race/finish when target laps complete",
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Enable interactive commands (start, pause, resume, stop, incident, speed, laps, status)",
    )
    parser.add_argument(
        "--wait-for-start",
        action="store_true",
        help="With --interactive, wait for explicit 'start' command before running ticks",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    """CLI entrypoint returning process exit code."""
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    config = SimulatorConfig(
        backend_url=args.backend_url,
        race_name=args.race_name,
        track_name=args.track_name,
        total_laps=args.laps,
        simulation_speed=args.speed,
        incident=IncidentScenario(args.incident),
        initial_fuel_litres=args.fuel,
        auto_start_race=not args.no_auto_start,
        finish_race_on_complete=args.finish_race,
        seed=args.seed,
    )

    controller = SimulatorController(config=config)
    summary = controller.run(
        interactive=args.interactive,
        start_immediately=not (args.interactive and args.wait_for_start),
    )
    print(f"[SUMMARY] {summary}")
    return 1 if summary["failed_count"] > 0 or summary["controller_state"] == ControllerState.STOPPED.value and summary["completed_laps"] == 0 else 0
