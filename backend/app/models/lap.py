"""Lap summary database model."""

from datetime import datetime, timezone
from typing import Any, Dict

from sqlalchemy.orm import validates

from app.extensions import db


def utc_now() -> datetime:
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc)


class Lap(db.Model):
    """Stores per-lap aggregated metrics for a race session."""

    __tablename__ = "laps"
    __table_args__ = (
        db.UniqueConstraint("race_id", "lap_number", name="uq_race_lap_number"),
    )

    id = db.Column(db.Integer, primary_key=True)
    race_id = db.Column(db.Integer, db.ForeignKey("races.id"), nullable=False, index=True)
    lap_number = db.Column(db.Integer, nullable=False)
    lap_time_seconds = db.Column(db.Float, nullable=False)
    avg_speed_kmh = db.Column(db.Float, nullable=True)
    max_speed_kmh = db.Column(db.Float, nullable=True)
    fuel_remaining_litres = db.Column(db.Float, nullable=True)
    avg_tyre_temp = db.Column(db.Float, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    race = db.relationship("Race", back_populates="laps")

    @validates("lap_number")
    def validate_lap_number(self, key: str, value: Any) -> int:
        """Ensure lap_number is a positive integer."""
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise ValueError("lap_number must be a positive integer.")
        return value

    @validates("lap_time_seconds")
    def validate_lap_time(self, key: str, value: Any) -> float:
        """Ensure lap_time_seconds is non-negative."""
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
            raise ValueError("lap_time_seconds must be a non-negative number.")
        return float(value)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize lap record to a JSON-friendly dictionary."""
        return {
            "id": self.id,
            "race_id": self.race_id,
            "lap_number": self.lap_number,
            "lap_time_seconds": self.lap_time_seconds,
            "avg_speed_kmh": self.avg_speed_kmh,
            "max_speed_kmh": self.max_speed_kmh,
            "fuel_remaining_litres": self.fuel_remaining_litres,
            "avg_tyre_temp": self.avg_tyre_temp,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
