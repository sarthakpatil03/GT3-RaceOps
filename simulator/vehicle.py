"""APEX-01 GT3 vehicle telemetry physics and incident simulation model."""

import random
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from simulator.config import IncidentScenario, SimulatorConfig
from simulator.track import GT3CircuitModel, SegmentType, TrackSegment


# Speed thresholds (km/h) for 6-speed GT3 sequential gearbox: (min_speed, max_speed)
GEAR_BANDS: List[Tuple[int, float, float]] = [
    (1, 0.0, 92.0),
    (2, 82.0, 134.0),
    (3, 124.0, 176.0),
    (4, 166.0, 218.0),
    (5, 208.0, 256.0),
    (6, 246.0, 305.0),
]


def clamp(value: float, low: float, high: float) -> float:
    """Clamp numeric value within [low, high]."""
    return max(low, min(high, value))


@dataclass
class VehicleState:
    """Mutable dynamic state of APEX-01."""

    speed_kmh: float = 110.0
    rpm: int = 4800
    gear: int = 2
    throttle_percent: float = 75.0
    brake_percent: float = 0.0
    front_left_tyre_temp: float = 83.0
    front_right_tyre_temp: float = 84.5
    rear_left_tyre_temp: float = 81.5
    rear_right_tyre_temp: float = 82.5
    brake_temp: float = 360.0
    fuel_litres: float = 105.0
    lap_number: int = 1
    lap_time_seconds: float = 0.0
    distance_m: float = 0.0


class GT3VehicleSimulator:
    """Simulates realistic telemetry for Apex Motorsport's APEX-01 GT3 car."""

    def __init__(
        self,
        config: Optional[SimulatorConfig] = None,
        circuit: Optional[GT3CircuitModel] = None,
    ) -> None:
        self.config = config or SimulatorConfig()
        self.config.validate()
        self.circuit = circuit or GT3CircuitModel(self.config.track_name)
        self._rng = random.Random(self.config.seed)

        initial_fuel = self.config.initial_fuel_litres
        if self.config.incident == IncidentScenario.LOW_FUEL:
            initial_fuel = min(initial_fuel, 13.5)

        self.state = VehicleState(fuel_litres=initial_fuel)
        self.completed_laps: List[Dict[str, Any]] = []
        self._lap_pace_factor: float = 1.0
        self._lap_speed_samples: List[float] = []

    def set_incident(self, scenario: IncidentScenario) -> None:
        """Update active incident scenario during simulation."""
        self.config.incident = scenario
        if scenario == IncidentScenario.LOW_FUEL and self.state.fuel_litres > 14.0:
            self.state.fuel_litres = 13.5

    def _select_gear_and_rpm(self, speed_kmh: float) -> Tuple[int, int]:
        """Determine consistent gear (1-6) and RPM (1800-8450) from current speed."""
        current_gear = self.state.gear
        chosen_gear = 1

        # Prefer holding current gear within its hysteresis band before shifting
        for gear_num, low_spd, high_spd in GEAR_BANDS:
            if gear_num == current_gear and low_spd <= speed_kmh <= high_spd:
                chosen_gear = gear_num
                break
        else:
            for gear_num, low_spd, high_spd in GEAR_BANDS:
                if speed_kmh <= high_spd:
                    chosen_gear = gear_num
                    break
            else:
                chosen_gear = 6

        _, band_low, band_high = GEAR_BANDS[chosen_gear - 1]
        if chosen_gear == 1:
            ratio = clamp(speed_kmh / band_high, 0.0, 1.0)
            rpm = 2000.0 + ratio * 6350.0
        else:
            effective_low = band_low * 0.68
            ratio = clamp((speed_kmh - effective_low) / (band_high - effective_low), 0.0, 1.0)
            rpm = 4600.0 + ratio * 3800.0

        if self.config.incident == IncidentScenario.PERFORMANCE_DEGRADATION:
            rpm *= 0.91

        return chosen_gear, int(round(clamp(rpm, 1800.0, 8500.0)))

    def _compute_pedals_and_speed(self, segment: TrackSegment, dt: float) -> Tuple[float, float, float]:
        """Compute realistic throttle %, brake %, and next speed (km/h)."""
        pace_multiplier = self._lap_pace_factor
        max_accel_kmh_s = 34.0
        max_decel_kmh_s = 62.0

        if self.config.incident == IncidentScenario.PERFORMANCE_DEGRADATION:
            pace_multiplier *= 0.82
            max_accel_kmh_s *= 0.72

        target_speed = segment.target_speed_kmh * pace_multiplier
        target_speed += self._rng.uniform(-2.5, 2.5)
        target_speed = clamp(target_speed, 50.0, 295.0)

        delta = target_speed - self.state.speed_kmh
        if segment.segment_type == SegmentType.BRAKING_ZONE or delta < -8.0:
            brake_pct = clamp(abs(delta) * 1.4 + segment.braking_intensity * 45.0, 15.0, 100.0)
            throttle_pct = 0.0
            decel = max_decel_kmh_s * (brake_pct / 100.0) * dt
            next_speed = max(target_speed, self.state.speed_kmh - decel)
        elif delta > 4.0:
            throttle_pct = clamp(65.0 + delta * 0.8, 40.0, 100.0)
            if self.config.incident == IncidentScenario.PERFORMANCE_DEGRADATION:
                throttle_pct = min(throttle_pct, 84.0)
            brake_pct = 0.0
            accel = max_accel_kmh_s * (throttle_pct / 100.0) * dt
            next_speed = min(target_speed, self.state.speed_kmh + accel)
        else:
            # Maintenance throttle through corners or at top straight speed
            throttle_pct = 96.0 if segment.segment_type == SegmentType.STRAIGHT else 58.0
            brake_pct = clamp(segment.braking_intensity * 25.0, 0.0, 25.0)
            next_speed = self.state.speed_kmh + delta * clamp(dt * 1.5, 0.1, 0.9)

        if self.state.fuel_litres <= 0.0:
            throttle_pct = 0.0
            next_speed = max(0.0, self.state.speed_kmh - 18.0 * dt)

        return (
            round(clamp(next_speed, 0.0, 320.0), 2),
            round(clamp(throttle_pct, 0.0, 100.0), 2),
            round(clamp(brake_pct, 0.0, 100.0), 2),
        )

    def _update_temperatures(self, segment: TrackSegment, speed_kmh: float, brake_pct: float, dt: float) -> None:
        """Update 4-wheel tyre temperatures and brake temperature."""
        incident = self.config.incident
        ambient = 24.0

        # Base tyre thermal equilibrium driven by lateral load & speed
        tyre_heat_rate = (0.45 + segment.lateral_load * 1.9 + (speed_kmh / 280.0) * 0.5) * dt
        tyre_cool_factor = 0.025 * dt

        if incident == IncidentScenario.TYRE_OVERHEATING:
            tyre_heat_rate *= 2.4
            tyre_cool_factor *= 0.35

        # Slight realistic asymmetry across front-right / front-left / rears
        corner_loads = {
            "front_left_tyre_temp": 1.00,
            "front_right_tyre_temp": 1.06,
            "rear_left_tyre_temp": 0.94,
            "rear_right_tyre_temp": 0.97,
        }
        for attr, load_factor in corner_loads.items():
            current = getattr(self.state, attr)
            cooling = (current - ambient) * tyre_cool_factor
            noise = self._rng.uniform(-0.15, 0.20)
            updated = current + (tyre_heat_rate * load_factor) - cooling + noise
            setattr(self.state, attr, round(clamp(updated, 20.0, 135.0), 2))

        # Brake temperature rises sharply under braking and cools on straights
        brake_heat = (brake_pct / 100.0) * 95.0 * dt
        airflow_cooling = (self.state.brake_temp - 220.0) * (0.045 + (speed_kmh / 300.0) * 0.06) * dt
        if incident == IncidentScenario.BRAKE_OVERHEATING:
            brake_heat *= 2.15
            airflow_cooling *= 0.38

        next_brake_temp = self.state.brake_temp + brake_heat - max(0.0, airflow_cooling)
        self.state.brake_temp = round(clamp(next_brake_temp, 80.0, 980.0), 2)

    def _update_fuel(self, throttle_pct: float, rpm: int, dt: float) -> None:
        """Consume fuel proportional to throttle and RPM."""
        # ~2.5-2.8 L per ~115s lap => ~0.024 L/s average at race pace
        burn_rate = (0.006 + (throttle_pct / 100.0) * 0.022) * (0.6 + 0.4 * (rpm / 8500.0))
        if self.config.incident == IncidentScenario.LOW_FUEL:
            burn_rate *= 1.35
        self.state.fuel_litres = round(max(0.0, self.state.fuel_litres - burn_rate * dt), 3)

    def step(self, dt_seconds: Optional[float] = None) -> Dict[str, Any]:
        """Advance the simulation by one tick and return a backend-compatible payload."""
        dt = dt_seconds if dt_seconds is not None else self.config.tick_seconds
        segment = self.circuit.get_segment_at_distance(self.state.distance_m)

        speed_kmh, throttle_pct, brake_pct = self._compute_pedals_and_speed(segment, dt)
        gear, rpm = self._select_gear_and_rpm(speed_kmh)
        self._update_temperatures(segment, speed_kmh, brake_pct, dt)
        self._update_fuel(throttle_pct, rpm, dt)

        self.state.speed_kmh = speed_kmh
        self.state.throttle_percent = throttle_pct
        self.state.brake_percent = brake_pct
        self.state.gear = gear
        self.state.rpm = rpm
        self._lap_speed_samples.append(speed_kmh)

        distance_step = (speed_kmh / 3.6) * dt
        self.state.distance_m += distance_step
        self.state.lap_time_seconds = round(self.state.lap_time_seconds + dt, 2)

        emitted_lap_number = self.state.lap_number
        emitted_lap_time = self.state.lap_time_seconds

        # Handle lap boundary cleanly so the final sample of a lap records the full lap time
        if self.state.distance_m >= self.circuit.total_length_m:
            avg_lap_speed = round(sum(self._lap_speed_samples) / len(self._lap_speed_samples), 2)
            self.completed_laps.append(
                {
                    "lap_number": emitted_lap_number,
                    "lap_time_seconds": emitted_lap_time,
                    "avg_speed_kmh": avg_lap_speed,
                    "fuel_remaining_litres": self.state.fuel_litres,
                }
            )
            self.state.distance_m -= self.circuit.total_length_m
            self.state.lap_number += 1
            self.state.lap_time_seconds = 0.0
            self._lap_speed_samples = []
            # Small realistic lap-to-lap pace variation (+/- 1.5%)
            self._lap_pace_factor = self._rng.uniform(0.985, 1.015)

        return {
            "speed_kmh": self.state.speed_kmh,
            "rpm": self.state.rpm,
            "gear": self.state.gear,
            "throttle_percent": self.state.throttle_percent,
            "brake_percent": self.state.brake_percent,
            "front_left_tyre_temp": self.state.front_left_tyre_temp,
            "front_right_tyre_temp": self.state.front_right_tyre_temp,
            "rear_left_tyre_temp": self.state.rear_left_tyre_temp,
            "rear_right_tyre_temp": self.state.rear_right_tyre_temp,
            "brake_temp": self.state.brake_temp,
            "fuel_litres": self.state.fuel_litres,
            "lap_number": emitted_lap_number,
            "lap_time_seconds": emitted_lap_time,
        }
