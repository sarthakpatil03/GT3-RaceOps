"""Configuration and scenario definitions for the APEX-01 GT3 telemetry simulator."""

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class IncidentScenario(str, Enum):
    """Supported incident and race condition scenarios."""

    NORMAL_RACE = "NORMAL_RACE"
    TYRE_OVERHEATING = "TYRE_OVERHEATING"
    BRAKE_OVERHEATING = "BRAKE_OVERHEATING"
    LOW_FUEL = "LOW_FUEL"
    PERFORMANCE_DEGRADATION = "PERFORMANCE_DEGRADATION"


@dataclass
class SimulatorConfig:
    """Runtime configuration for APEX-01 telemetry simulation."""

    backend_url: str = "http://127.0.0.1:5000"
    race_name: str = "Apex GT3 Endurance Simulation"
    track_name: str = "Circuit de Spa-Francorchamps"
    total_laps: int = 3
    tick_seconds: float = 1.0
    simulation_speed: float = 10.0
    initial_fuel_litres: float = 105.0
    incident: IncidentScenario = IncidentScenario.NORMAL_RACE
    auto_start_race: bool = True
    finish_race_on_complete: bool = False
    request_timeout_seconds: float = 5.0
    seed: Optional[int] = None

    def validate(self) -> None:
        """Validate simulator configuration bounds."""
        if self.total_laps < 1:
            raise ValueError("total_laps must be >= 1.")
        if self.tick_seconds <= 0.0:
            raise ValueError("tick_seconds must be > 0.")
        if self.simulation_speed < 0.0:
            raise ValueError("simulation_speed must be >= 0 (0 means no sleep).")
        if self.initial_fuel_litres <= 0.0 or self.initial_fuel_litres > 120.0:
            raise ValueError("initial_fuel_litres must be in (0, 120].")
        if self.request_timeout_seconds <= 0.0:
            raise ValueError("request_timeout_seconds must be > 0.")
