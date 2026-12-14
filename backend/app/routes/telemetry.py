"""Telemetry ingestion, retrieval, and basic analytics endpoints."""

from typing import Optional

from flask import Blueprint, current_app, jsonify, request

from app.extensions import db
from app.models.race import Race
from app.models.telemetry import Telemetry
from app.services.analytics_service import compute_basic_analytics
from app.services.telemetry_service import (
    TelemetryValidationError,
    get_active_race,
    record_telemetry,
)

telemetry_bp = Blueprint("telemetry", __name__, url_prefix="/api")


def _resolve_target_race(race_id_param: Optional[str]) -> Optional[Race]:
    """Resolve race from explicit race_id query param, else active race, else latest race."""
    if race_id_param is not None:
        try:
            race_id = int(race_id_param)
        except ValueError:
            raise ValueError("Query parameter 'race_id' must be an integer.")
        if race_id < 1:
            raise ValueError("Query parameter 'race_id' must be >= 1.")
        return db.session.get(Race, race_id)

    active = get_active_race()
    if active is not None:
        return active
    return Race.query.order_by(Race.id.desc()).first()


@telemetry_bp.route("/telemetry", methods=["POST"])
def ingest_telemetry():
    """Validate and store a single telemetry sample for the active race."""
    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({"error": "Invalid or missing JSON payload."}), 400

    try:
        telemetry, lap = record_telemetry(payload)
    except TelemetryValidationError as exc:
        current_app.logger.warning(
            "Telemetry validation failed",
            extra={
                "event": "telemetry_ingestion_error",
                "reason": "validation_failed",
                "error_count": len(exc.errors),
            },
        )
        return jsonify({"error": "Telemetry validation failed.", "details": exc.errors}), 400
    except LookupError as exc:
        current_app.logger.warning(
            "Telemetry rejected: no active race",
            extra={"event": "telemetry_ingestion_error", "reason": "no_active_race"},
        )
        return jsonify({"error": str(exc)}), 409

    return (
        jsonify(
            {
                "message": "Telemetry recorded.",
                "telemetry": telemetry.to_dict(),
                "lap": lap.to_dict(),
            }
        ),
        201,
    )


@telemetry_bp.route("/telemetry/latest", methods=["GET"])
def get_latest_telemetry():
    """Return the most recent telemetry sample for the target or active race."""
    try:
        race = _resolve_target_race(request.args.get("race_id"))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    if race is None:
        return jsonify({"error": "No race found."}), 404

    latest = (
        Telemetry.query.filter_by(race_id=race.id)
        .order_by(Telemetry.recorded_at.desc(), Telemetry.id.desc())
        .first()
    )
    if latest is None:
        return jsonify({"error": "No telemetry records found for this race."}), 404

    return jsonify({"race_id": race.id, "telemetry": latest.to_dict()}), 200


@telemetry_bp.route("/telemetry/history", methods=["GET"])
def get_telemetry_history():
    """Return paginated historical telemetry records."""
    try:
        page = int(request.args.get("page", 1))
        per_page = int(request.args.get("per_page", 50))
    except ValueError:
        return jsonify({"error": "'page' and 'per_page' must be integers."}), 400

    if page < 1:
        return jsonify({"error": "'page' must be >= 1."}), 400
    if per_page < 1 or per_page > 200:
        return jsonify({"error": "'per_page' must be between 1 and 200."}), 400

    query = Telemetry.query

    race_id_param = request.args.get("race_id")
    if race_id_param is not None:
        try:
            race_id = int(race_id_param)
        except ValueError:
            return jsonify({"error": "'race_id' must be an integer."}), 400
        if race_id < 1:
            return jsonify({"error": "'race_id' must be >= 1."}), 400
        query = query.filter_by(race_id=race_id)

    lap_param = request.args.get("lap_number")
    if lap_param is not None:
        try:
            lap_number = int(lap_param)
        except ValueError:
            return jsonify({"error": "'lap_number' must be an integer."}), 400
        if lap_number < 1:
            return jsonify({"error": "'lap_number' must be >= 1."}), 400
        query = query.filter_by(lap_number=lap_number)

    pagination = query.order_by(Telemetry.id.desc()).paginate(
        page=page,
        per_page=per_page,
        error_out=False,
    )

    return (
        jsonify(
            {
                "items": [item.to_dict() for item in pagination.items],
                "pagination": {
                    "page": pagination.page,
                    "per_page": pagination.per_page,
                    "total": pagination.total,
                    "pages": pagination.pages,
                    "has_next": pagination.has_next,
                    "has_prev": pagination.has_prev,
                },
            }
        ),
        200,
    )


@telemetry_bp.route("/analytics/summary", methods=["GET"])
def get_analytics_summary():
    """Return basic Pandas/NumPy analytics for the active or specified race."""
    try:
        race = _resolve_target_race(request.args.get("race_id"))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    if race is None:
        return jsonify({"error": "No race found."}), 404

    records = (
        Telemetry.query.filter_by(race_id=race.id)
        .order_by(Telemetry.recorded_at.asc(), Telemetry.id.asc())
        .all()
    )
    summary = compute_basic_analytics(records)
    return jsonify({"race_id": race.id, "analytics": summary}), 200
