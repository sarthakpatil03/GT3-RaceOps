"""Telemetry validation, persistence, and lap summary aggregation service."""

import math
from typing import Any, Dict, List, Optional, Tuple

from flask import current_app

from app.extensions import db
from app.models.lap import Lap
from app.models.race import Race
from app.models.telemetry import TELEMETRY_RANGES, Telemetry

INT_FIELDS = ("rpm", "gear", "lap_number")
REQUIRED_FIELDS = tuple(TELEMETRY_RANGES.keys())


class TelemetryValidationError(ValueError):
    """Raised when incoming telemetry fails schema or range validation."""

    def __init__(self, errors: List[str]) -> None:
        super().__init__("; ".join(errors))
        self.errors = errors


def validate_telemetry_payload(payload: Any) -> Dict[str, Any]:
    """Validate incoming telemetry JSON payload and return normalized values."""
    if not isinstance(payload, dict):
        raise TelemetryValidationError(["Request body must be a JSON object."])

    errors: List[str] = []
    cleaned: Dict[str, Any] = {}

    for field in REQUIRED_FIELDS:
        if field not in payload or payload[field] is None:
            errors.append(f"Missing required field: '{field}'.")
            continue

        raw_value = payload[field]
        if isinstance(raw_value, bool) or not isinstance(raw_value, (int, float)):
            errors.append(f"Field '{field}' must be a number.")
            continue

        numeric_value = float(raw_value)
        if math.isnan(numeric_value) or math.isinf(numeric_value):
            errors.append(f"Field '{field}' must be a finite number.")
            continue

        if field in INT_FIELDS and isinstance(raw_value, float) and not raw_value.is_integer():
            errors.append(f"Field '{field}' must be an integer.")
            continue

        min_val, max_val = TELEMETRY_RANGES[field]
        if numeric_value < min_val or numeric_value > max_val:
            errors.append(f"Field '{field}' must be between {min_val} and {max_val}.")
            continue

        cleaned[field] = int(numeric_value) if field in INT_FIELDS else float(numeric_value)

    if (
        not errors
        and cleaned["throttle_percent"] > 50.0
        and cleaned["brake_percent"] > 50.0
    ):
        errors.append(
            "Invalid pedal input: 'throttle_percent' and 'brake_percent' cannot both exceed 50%."
        )

    if errors:
        raise TelemetryValidationError(errors)

    return cleaned


def get_active_race() -> Optional[Race]:
    """Return the currently active race session, if one exists."""
    return Race.query.filter_by(status="active").order_by(Race.id.desc()).first()


def _upsert_lap_summary(race_id: int, telemetry: Telemetry) -> Lap:
    """Create or update the Lap summary row for (race_id, lap_number)."""
    lap_samples = Telemetry.query.filter_by(
        race_id=race_id,
        lap_number=telemetry.lap_number,
    ).all()

    speeds = [sample.speed_kmh for sample in lap_samples]
    tyre_avgs = [
        (
            sample.front_left_tyre_temp
            + sample.front_right_tyre_temp
            + sample.rear_left_tyre_temp
            + sample.rear_right_tyre_temp
        )
        / 4.0
        for sample in lap_samples
    ]

    avg_speed = round(sum(speeds) / len(speeds), 2)
    max_speed = round(max(speeds), 2)
    avg_tyre_temp = round(sum(tyre_avgs) / len(tyre_avgs), 2)

    lap = Lap.query.filter_by(race_id=race_id, lap_number=telemetry.lap_number).first()
    if lap is None:
        lap = Lap(
            race_id=race_id,
            lap_number=telemetry.lap_number,
            lap_time_seconds=telemetry.lap_time_seconds,
            avg_speed_kmh=avg_speed,
            max_speed_kmh=max_speed,
            fuel_remaining_litres=telemetry.fuel_litres,
            avg_tyre_temp=avg_tyre_temp,
        )
        db.session.add(lap)
    else:
        lap.lap_time_seconds = telemetry.lap_time_seconds
        lap.avg_speed_kmh = avg_speed
        lap.max_speed_kmh = max_speed
        lap.fuel_remaining_litres = telemetry.fuel_litres
        lap.avg_tyre_temp = avg_tyre_temp

    return lap


def record_telemetry(payload: Any) -> Tuple[Telemetry, Lap]:
    """Validate and persist a telemetry sample for the active race."""
    cleaned = validate_telemetry_payload(payload)
    active_race = get_active_race()
    if active_race is None:
        raise LookupError("No active race session. Start a race before sending telemetry.")

    telemetry = Telemetry(race_id=active_race.id, **cleaned)
    db.session.add(telemetry)
    db.session.flush()

    lap = _upsert_lap_summary(active_race.id, telemetry)
    db.session.commit()

    metrics = current_app.extensions.get("prometheus_metrics")
    if metrics:
        metrics["telemetry_records_ingested_total"].inc()

    return telemetry, lap
