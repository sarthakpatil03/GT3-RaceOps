"""Vehicle telemetry database model."""

from datetime import datetime, timezone
from typing import Any, Dict, Tuple

from sqlalchemy.orm import validates

from app.extensions import db


def utc_now() -> datetime:
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc)


TELEMETRY_RANGES: Dict[str, Tuple[float, float]] = {
    "speed_kmh": (0.0, 350.0),
    "rpm": (0.0, 10000.0),
    "gear": (0.0, 6.0),
    "throttle_percent": (0.0, 100.0),
    "brake_percent": (0.0, 100.0),
    "front_left_tyre_temp": (-20.0, 200.0),
    "front_right_tyre_temp": (-20.0, 200.0),
    "rear_left_tyre_temp": (-20.0, 200.0),
    "rear_right_tyre_temp": (-20.0, 200.0),
    "brake_temp": (0.0, 1200.0),
    "fuel_litres": (0.0, 120.0),
    "lap_number": (1.0, 10000.0),
    "lap_time_seconds": (0.0, 3600.0),
}


class Telemetry(db.Model):
    """Stores time-series vehicle telemetry samples for an active race."""

    __tablename__ = "telemetry"

    id = db.Column(db.Integer, primary_key=True)
    race_id = db.Column(db.Integer, db.ForeignKey("races.id"), nullable=False, index=True)
    speed_kmh = db.Column(db.Float, nullable=False)
    rpm = db.Column(db.Integer, nullable=False)
    gear = db.Column(db.Integer, nullable=False)
    throttle_percent = db.Column(db.Float, nullable=False)
    brake_percent = db.Column(db.Float, nullable=False)
    front_left_tyre_temp = db.Column(db.Float, nullable=False)
    front_right_tyre_temp = db.Column(db.Float, nullable=False)
    rear_left_tyre_temp = db.Column(db.Float, nullable=False)
    rear_right_tyre_temp = db.Column(db.Float, nullable=False)
    brake_temp = db.Column(db.Float, nullable=False)
    fuel_litres = db.Column(db.Float, nullable=False)
    lap_number = db.Column(db.Integer, nullable=False, index=True)
    lap_time_seconds = db.Column(db.Float, nullable=False)
    recorded_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now, index=True)

    race = db.relationship("Race", back_populates="telemetry_records")

    @validates(*TELEMETRY_RANGES.keys())
    def validate_numeric_bounds(self, key: str, value: Any) -> Any:
        """Enforce numeric types and physical bounds at the model layer."""
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{key} must be a valid number.")
        min_val, max_val = TELEMETRY_RANGES[key]
        if value < min_val or value > max_val:
            raise ValueError(f"{key} must be between {min_val} and {max_val}.")
        if key in ("rpm", "gear", "lap_number"):
            return int(value)
        return float(value)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize telemetry sample to a JSON-friendly dictionary."""
        return {
            "id": self.id,
            "race_id": self.race_id,
            "speed_kmh": self.speed_kmh,
            "rpm": self.rpm,
            "gear": self.gear,
            "throttle_percent": self.throttle_percent,
            "brake_percent": self.brake_percent,
            "front_left_tyre_temp": self.front_left_tyre_temp,
            "front_right_tyre_temp": self.front_right_tyre_temp,
            "rear_left_tyre_temp": self.rear_left_tyre_temp,
            "rear_right_tyre_temp": self.rear_right_tyre_temp,
            "brake_temp": self.brake_temp,
            "fuel_litres": self.fuel_litres,
            "lap_number": self.lap_number,
            "lap_time_seconds": self.lap_time_seconds,
            "recorded_at": self.recorded_at.isoformat() if self.recorded_at else None,
        }
