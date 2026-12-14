"""Pit strategy recommendation history database model."""

from datetime import datetime, timezone
from typing import Any, Dict

from app.extensions import db


def utc_now() -> datetime:
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc)


class PitRecommendation(db.Model):
    """Stores historical pit wall decision-support recommendations for a race."""

    __tablename__ = "pit_recommendations"

    id = db.Column(db.Integer, primary_key=True)
    race_id = db.Column(db.Integer, db.ForeignKey("races.id"), nullable=False, index=True)
    lap_number = db.Column(db.Integer, nullable=True)
    decision = db.Column(db.String(32), nullable=False)
    urgency = db.Column(db.String(16), nullable=False)
    priority = db.Column(db.String(8), nullable=False)
    race_condition = db.Column(db.String(24), nullable=False)
    reason_summary = db.Column(db.Text, nullable=False)
    fuel_litres = db.Column(db.Float, nullable=True)
    hottest_tyre_temp = db.Column(db.Float, nullable=True)
    brake_temp_c = db.Column(db.Float, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now, index=True)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize pit recommendation history record."""
        return {
            "id": self.id,
            "race_id": self.race_id,
            "lap_number": self.lap_number,
            "decision": self.decision,
            "urgency": self.urgency,
            "priority": self.priority,
            "race_condition": self.race_condition,
            "reason_summary": self.reason_summary,
            "fuel_litres": self.fuel_litres,
            "hottest_tyre_temp": self.hottest_tyre_temp,
            "brake_temp_c": self.brake_temp_c,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
