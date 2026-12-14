"""Pit Wall Strategy & Decision Support API endpoints."""

from typing import Optional

from flask import Blueprint, jsonify, request

from app.extensions import db
from app.models.pit_recommendation import PitRecommendation
from app.models.race import Race
from app.services.pit_strategy_service import evaluate_pit_strategy
from app.services.telemetry_service import get_active_race

strategy_bp = Blueprint("strategy", __name__, url_prefix="/api/strategy")


def _parse_positive_int(raw: Optional[str], name: str) -> Optional[int]:
    if raw is None or raw == "":
        return None
    try:
        val = int(raw)
    except ValueError:
        raise ValueError(f"Query parameter '{name}' must be an integer.")
    if val < 1:
        raise ValueError(f"Query parameter '{name}' must be >= 1.")
    return val


def _resolve_race(race_id_param: Optional[str]) -> Optional[Race]:
    race_id = _parse_positive_int(race_id_param, "race_id")
    if race_id is not None:
        return db.session.get(Race, race_id)
    active = get_active_race()
    if active is not None:
        return active
    return Race.query.order_by(Race.id.desc()).first()


@strategy_bp.route("/pit", methods=["GET"])
def get_pit_strategy():
    """Evaluate and return Pit Wall decision support for the active or specified race."""
    try:
        race = _resolve_race(request.args.get("race_id"))
        target_laps = _parse_positive_int(request.args.get("target_laps"), "target_laps")
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    result = evaluate_pit_strategy(race=race, target_laps=target_laps)
    return jsonify(result), 200


@strategy_bp.route("/history", methods=["GET"])
def get_pit_strategy_history():
    """Return recent pit strategy recommendation history for the active or specified race."""
    try:
        race = _resolve_race(request.args.get("race_id"))
        limit = _parse_positive_int(request.args.get("limit"), "limit") or 20
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    limit = min(limit, 100)
    if race is None:
        return jsonify({"race_id": None, "history": []}), 200

    entries = (
        PitRecommendation.query.filter_by(race_id=race.id)
        .order_by(PitRecommendation.id.desc())
        .limit(limit)
        .all()
    )
    return jsonify({"race_id": race.id, "history": [e.to_dict() for e in entries]}), 200
