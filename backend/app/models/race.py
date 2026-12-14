"""Race session database model."""

from datetime import datetime, timezone
from typing import Any, Dict

from sqlalchemy.orm import validates

from app.extensions import db


def utc_now() -> datetime:
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc)


class Race(db.Model):
    """Represents a single endurance race session for APEX-01."""

    __tablename__ = "races"

    VALID_STATUSES = ("active", "finished")

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, default="Apex GT3 Endurance Race")
    track_name = db.Column(db.String(120), nullable=False, default="Circuit de Spa-Francorchamps")
    car_id = db.Column(db.String(32), nullable=False, default="APEX-01")
    status = db.Column(db.String(20), nullable=False, default="active", index=True)
    started_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)
    finished_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)

    telemetry_records = db.relationship(
        "Telemetry",
        back_populates="race",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    laps = db.relationship(
        "Lap",
        back_populates="race",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    @validates("status")
    def validate_status(self, key: str, value: str) -> str:
        """Ensure race status is either 'active' or 'finished'."""
        if value not in self.VALID_STATUSES:
            raise ValueError(f"Invalid race status '{value}'. Must be one of {self.VALID_STATUSES}.")
        return value

    @validates("name", "track_name", "car_id")
    def validate_non_empty_strings(self, key: str, value: str) -> str:
        """Ensure text metadata fields are non-empty and within column limits."""
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{key} must be a non-empty string.")
        cleaned = value.strip()
        max_len = 32 if key == "car_id" else 120
        if len(cleaned) > max_len:
            raise ValueError(f"{key} must not exceed {max_len} characters.")
        return cleaned

    def to_dict(self) -> Dict[str, Any]:
        """Serialize race session to a JSON-friendly dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "track_name": self.track_name,
            "car_id": self.car_id,
            "status": self.status,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "finished_at": self.finished_at.isoformat() if self.finished_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
