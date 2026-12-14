"""Automated unit and contract tests for the APEX-01 GT3 telemetry simulator."""

import sys
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
BACKEND_ROOT = REPO_ROOT / "backend"
for path in (str(REPO_ROOT), str(BACKEND_ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

from app.models.telemetry import TELEMETRY_RANGES  # noqa: E402
from app.services.telemetry_service import validate_telemetry_payload  # noqa: E402
from simulator.cli import ControllerState, SimulatorController  # noqa: E402
from simulator.client import BackendApiError  # noqa: E402
from simulator.config import IncidentScenario, SimulatorConfig  # noqa: E402
from simulator.track import GT3CircuitModel, SegmentType  # noqa: E402
from simulator.vehicle import GT3VehicleSimulator  # noqa: E402


class _FakeApiClient:
    """In-memory fake API client for testing controller & failure handling."""

    def __init__(self, fail_on_send: bool = False) -> None:
        self.fail_on_send = fail_on_send
        self.sent_payloads: List[Dict[str, Any]] = []
        self.race_finished = False

    def ensure_active_race(self, name: str, track_name: str, auto_start: bool = True) -> Dict[str, Any]:
        return {"id": 1, "name": name, "track_name": track_name, "status": "active"}

    def send_telemetry(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        if self.fail_on_send:
            raise BackendApiError("Simulated connection refused")
        self.sent_payloads.append(payload)
        return {"message": "Telemetry recorded."}

    def finish_race(self) -> Dict[str, Any]:
        self.race_finished = True
        return {"message": "Race finished."}


def _run_ticks(sim: GT3VehicleSimulator, target_laps: int = 1, max_ticks: int = 1200) -> List[Dict[str, Any]]:
    samples: List[Dict[str, Any]] = []
    for _ in range(max_ticks):
        samples.append(sim.step(1.0))
        if len(sim.completed_laps) >= target_laps:
            break
    return samples


def test_track_model_has_all_segment_types():
    """Verify the GT3 circuit includes straights, braking zones, and slow/medium/fast corners."""
    circuit = GT3CircuitModel()
    segment_types = {seg.segment_type for seg in circuit.segments}
    assert segment_types == {
        SegmentType.STRAIGHT,
        SegmentType.BRAKING_ZONE,
        SegmentType.SLOW_CORNER,
        SegmentType.MEDIUM_CORNER,
        SegmentType.FAST_CORNER,
    }
    assert circuit.total_length_m > 5000.0


def test_telemetry_generation_bounds_and_backend_compatibility():
    """Every generated sample must satisfy backend schema, types, and physical bounds."""
    sim = GT3VehicleSimulator(SimulatorConfig(seed=42, total_laps=2))
    samples = _run_ticks(sim, target_laps=2)

    assert len(samples) > 100
    expected_keys = set(TELEMETRY_RANGES.keys())

    for sample in samples:
        assert set(sample.keys()) == expected_keys
        cleaned = validate_telemetry_payload(sample)
        assert isinstance(cleaned["rpm"], int)
        assert isinstance(cleaned["gear"], int)
        assert isinstance(cleaned["lap_number"], int)


def test_gear_and_rpm_consistency():
    """Verify gear (1-6) and RPM (1800-8500) align consistently with vehicle speed."""
    sim = GT3VehicleSimulator(SimulatorConfig(seed=7))
    samples = _run_ticks(sim, target_laps=1)

    low_speed_gears = [s["gear"] for s in samples if s["speed_kmh"] < 80.0]
    high_speed_gears = [s["gear"] for s in samples if s["speed_kmh"] > 248.0]

    assert all(1 <= s["gear"] <= 6 for s in samples)
    assert all(1800 <= s["rpm"] <= 8500 for s in samples)
    assert low_speed_gears and max(low_speed_gears) <= 2
    assert high_speed_gears and min(high_speed_gears) >= 5


def test_lap_progression_and_timing_consistency():
    """Verify multi-lap progression, lap time consistency, and slight lap variations."""
    sim = GT3VehicleSimulator(SimulatorConfig(seed=123, total_laps=3))
    samples = _run_ticks(sim, target_laps=3, max_ticks=2000)

    assert len(sim.completed_laps) == 3
    lap_numbers = [lap["lap_number"] for lap in sim.completed_laps]
    assert lap_numbers == [1, 2, 3]

    lap_times = [lap["lap_time_seconds"] for lap in sim.completed_laps]
    assert all(90.0 <= t <= 220.0 for t in lap_times)
    # Variation between laps should produce distinct or slightly varying lap times
    assert len(set(lap_times)) >= 2

    # Within each lap, lap_time_seconds must be monotonically increasing
    for lap_num in (1, 2, 3):
        times = [s["lap_time_seconds"] for s in samples if s["lap_number"] == lap_num]
        assert times == sorted(times)
        assert times[-1] == sim.completed_laps[lap_num - 1]["lap_time_seconds"]


def test_fuel_consumption_is_realistic_and_monotonic():
    """Fuel must decrease steadily across ticks and remain >= 0."""
    sim = GT3VehicleSimulator(SimulatorConfig(seed=9, initial_fuel_litres=100.0))
    samples = _run_ticks(sim, target_laps=2)

    fuels = [s["fuel_litres"] for s in samples]
    assert fuels[0] < 100.0
    assert fuels[-1] < fuels[0]
    assert all(fuels[i] <= fuels[i - 1] for i in range(1, len(fuels)))
    assert all(f >= 0.0 for f in fuels)
    burned = 100.0 - fuels[-1]
    assert 3.0 <= burned <= 10.0


def test_incident_scenarios_produce_expected_telemetry_effects():
    """Each incident scenario must measurably alter telemetry in the expected direction."""
    normal_sim = GT3VehicleSimulator(SimulatorConfig(seed=10, incident=IncidentScenario.NORMAL_RACE))
    normal_samples = _run_ticks(normal_sim, target_laps=2)

    tyre_sim = GT3VehicleSimulator(SimulatorConfig(seed=10, incident=IncidentScenario.TYRE_OVERHEATING))
    tyre_samples = _run_ticks(tyre_sim, target_laps=2)
    max_tyre = max(
        max(s["front_left_tyre_temp"], s["front_right_tyre_temp"], s["rear_left_tyre_temp"], s["rear_right_tyre_temp"])
        for s in tyre_samples
    )
    assert max_tyre > 105.0

    brake_sim = GT3VehicleSimulator(SimulatorConfig(seed=10, incident=IncidentScenario.BRAKE_OVERHEATING))
    brake_samples = _run_ticks(brake_sim, target_laps=2)
    assert max(s["brake_temp"] for s in brake_samples) > 720.0

    low_fuel_sim = GT3VehicleSimulator(SimulatorConfig(seed=10, incident=IncidentScenario.LOW_FUEL))
    low_fuel_samples = _run_ticks(low_fuel_sim, target_laps=2)
    assert low_fuel_samples[0]["fuel_litres"] <= 14.0
    assert low_fuel_samples[-1]["fuel_litres"] < 9.0

    degraded_sim = GT3VehicleSimulator(SimulatorConfig(seed=10, incident=IncidentScenario.PERFORMANCE_DEGRADATION))
    degraded_samples = _run_ticks(degraded_sim, target_laps=2)
    normal_avg_speed = sum(s["speed_kmh"] for s in normal_samples) / len(normal_samples)
    degraded_avg_speed = sum(s["speed_kmh"] for s in degraded_samples) / len(degraded_samples)
    assert degraded_avg_speed < normal_avg_speed * 0.90
    assert degraded_sim.completed_laps[0]["lap_time_seconds"] > normal_sim.completed_laps[0]["lap_time_seconds"]


def test_controller_controls_and_error_tracking():
    """Verify CLI controller commands, completion flow, and non-silent failure tracking."""
    fake_ok = _FakeApiClient(fail_on_send=False)
    ctrl_ok = SimulatorController(
        config=SimulatorConfig(total_laps=1, simulation_speed=0.0, seed=5, finish_race_on_complete=True),
        api_client=fake_ok,  # type: ignore[arg-type]
        output_fn=lambda _msg: None,
    )
    ctrl_ok.handle_command("incident TYRE_OVERHEATING")
    ctrl_ok.handle_command("speed 0")
    ctrl_ok.handle_command("laps 1")
    summary = ctrl_ok.run()

    assert summary["controller_state"] == ControllerState.COMPLETED.value
    assert summary["completed_laps"] == 1
    assert summary["sent_count"] == len(fake_ok.sent_payloads) > 50
    assert summary["failed_count"] == 0
    assert fake_ok.race_finished is True

    # Verify pause / resume / stop transitions
    ctrl_ok.state = ControllerState.RUNNING
    ctrl_ok.pause()
    assert ctrl_ok.state == ControllerState.PAUSED
    ctrl_ok.resume()
    assert ctrl_ok.state == ControllerState.RUNNING
    ctrl_ok.stop()
    assert ctrl_ok.state == ControllerState.STOPPED

    # Verify failed telemetry submissions are tracked and never silently discarded
    fake_fail = _FakeApiClient(fail_on_send=True)
    ctrl_fail = SimulatorController(
        config=SimulatorConfig(total_laps=1, simulation_speed=0.0, seed=5),
        api_client=fake_fail,  # type: ignore[arg-type]
        output_fn=lambda _msg: None,
        max_consecutive_errors=3,
    )
    fail_summary = ctrl_fail.run()
    assert fail_summary["controller_state"] == ControllerState.STOPPED.value
    assert fail_summary["failed_count"] == 3
    assert len(ctrl_fail.failed_submissions) == 3
    assert fail_summary["last_error"] is not None
