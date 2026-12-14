"""Team and vehicle specification endpoints."""

from flask import Blueprint, jsonify

team_bp = Blueprint("team", __name__, url_prefix="/api")

TEAM_INFO = {
    "team_id": "APEX-MOTORSPORT",
    "name": "Apex Motorsport",
    "category": "GT3 Endurance",
    "headquarters": "Silverstone, United Kingdom",
    "car_number": 1,
    "car_id": "APEX-01",
    "principal": "Race Operations Engineering",
    "series": "GT3 Endurance Challenge",
}

CAR_SPECS = {
    "car_id": "APEX-01",
    "team": "Apex Motorsport",
    "class": "FIA GT3",
    "chassis": "Carbon-Aluminium Spaceframe GT3",
    "engine": "4.0L Twin-Turbo V8",
    "max_rpm": 8500,
    "gearbox": "6-Speed Sequential Paddle-Shift",
    "drivetrain": "Rear-Wheel Drive (RWD)",
    "dry_weight_kg": 1285,
    "fuel_capacity_litres": 120.0,
    "tyre_spec": "GT3 Endurance Slick (FL/FR/RL/RR)",
    "optimal_tyre_temp_c": {"min": 75.0, "max": 100.0},
    "optimal_brake_temp_c": {"min": 300.0, "max": 700.0},
}


@team_bp.route("/team", methods=["GET"])
def get_team():
    """Return Apex Motorsport team metadata."""
    return jsonify(TEAM_INFO), 200


@team_bp.route("/car", methods=["GET"])
def get_car():
    """Return APEX-01 vehicle specifications."""
    return jsonify(CAR_SPECS), 200
