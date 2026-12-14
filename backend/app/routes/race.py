"""Race lifecycle management endpoints."""

from datetime import datetime, timezone

from flask import Blueprint, current_app, jsonify, request

from app.extensions import db
from app.models.race import Race
from app.services.telemetry_service import get_active_race

race_bp = Blueprint("race", __name__, url_prefix="/api/race")


def _update_active_race_gauge(value: int) -> None:
    metrics = current_app.extensions.get("prometheus_metrics")
    if metrics:
        metrics["active_races"].set(value)


@race_bp.route("/start", methods=["POST"])
def start_race():
    """Start a new race session unless an active race already exists."""
    existing = get_active_race()
    if existing is not None:
        return (
            jsonify(
                {
                    "error": "An active race session is already running.",
                    "active_race": existing.to_dict(),
                }
            ),
            409,
        )

    payload = request.get_json(silent=True)
    if payload is None:
        if request.data and request.data.strip():
            return jsonify({"error": "Invalid JSON payload."}), 400
        payload = {}
    if not isinstance(payload, dict):
        return jsonify({"error": "Request body must be a JSON object."}), 400

    name = payload.get("name", "Apex GT3 Endurance Race")
    track_name = payload.get("track_name", "Circuit de Spa-Francorchamps")

    try:
        race = Race(
            name=name,
            track_name=track_name,
            car_id="APEX-01",
            status="active",
        )
        db.session.add(race)
        db.session.commit()
    except ValueError as exc:
        db.session.rollback()
        return jsonify({"error": str(exc)}), 400

    _update_active_race_gauge(1)
    current_app.logger.info(
        "Race session started",
        extra={
            "event": "race_started",
            "race_id": race.id,
            "race_name": race.name,
            "track_name": race.track_name,
            "car_id": race.car_id,
        },
    )
    return jsonify({"message": "Race started.", "race": race.to_dict()}), 201


@race_bp.route("/current", methods=["GET"])
def get_current_race():
    """Return the active race session and record counts."""
    active_race = get_active_race()
    if active_race is None:
        return jsonify({"error": "No active race session found.", "active": False}), 404

    race_data = active_race.to_dict()
    race_data["telemetry_count"] = active_race.telemetry_records.count()
    race_data["lap_count"] = active_race.laps.count()
    return jsonify({"active": True, "race": race_data}), 200


@race_bp.route("/finish", methods=["POST"])
def finish_race():
    """Finish the currently active race session."""
    active_race = get_active_race()
    if active_race is None:
        return jsonify({"error": "No active race session to finish."}), 404

    active_race.status = "finished"
    active_race.finished_at = datetime.now(timezone.utc)
    db.session.commit()

    _update_active_race_gauge(0)
    current_app.logger.info(
        "Race session finished",
        extra={
            "event": "race_finished",
            "race_id": active_race.id,
            "race_name": active_race.name,
            "car_id": active_race.car_id,
        },
    )
    return jsonify({"message": "Race finished.", "race": active_race.to_dict()}), 200
