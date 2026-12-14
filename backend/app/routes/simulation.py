"""Simulation control API endpoints."""

from flask import Blueprint, current_app, jsonify, request

from app.services.simulation_service import (
    SimulationConflictError,
    SimulationManager,
    SimulationValidationError,
)

simulation_bp = Blueprint("simulation", __name__, url_prefix="/api/simulation")


def _get_manager() -> SimulationManager:
    return current_app.extensions["simulation_manager"]


@simulation_bp.route("/status", methods=["GET"])
def get_simulation_status():
    """Return current simulator process status, metrics, and captured logs."""
    return jsonify(_get_manager().get_status()), 200


@simulation_bp.route("/start", methods=["POST"])
def start_simulation():
    """Validate configuration and launch the managed APEX-01 simulator subprocess."""
    payload = request.get_json(silent=True)
    if payload is None:
        if request.data and request.data.strip():
            return jsonify({"error": "Invalid JSON payload."}), 400
        payload = {}

    try:
        snapshot = _get_manager().start(payload)
    except SimulationValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    except SimulationConflictError as exc:
        return jsonify({"error": str(exc)}), 409
    except (FileNotFoundError, RuntimeError) as exc:
        return jsonify({"error": str(exc)}), 500

    return jsonify({"message": "Simulation started.", "simulation": snapshot}), 202


@simulation_bp.route("/pause", methods=["POST"])
def pause_simulation():
    """Pause the currently running simulation."""
    try:
        snapshot = _get_manager().pause()
    except SimulationConflictError as exc:
        return jsonify({"error": str(exc)}), 409
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 500

    return jsonify({"message": "Simulation paused.", "simulation": snapshot}), 200


@simulation_bp.route("/resume", methods=["POST"])
def resume_simulation():
    """Resume a paused simulation."""
    try:
        snapshot = _get_manager().resume()
    except SimulationConflictError as exc:
        return jsonify({"error": str(exc)}), 409
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 500

    return jsonify({"message": "Simulation resumed.", "simulation": snapshot}), 200


@simulation_bp.route("/stop", methods=["POST"])
def stop_simulation():
    """Stop an active or paused simulation."""
    try:
        snapshot = _get_manager().stop()
    except SimulationConflictError as exc:
        return jsonify({"error": str(exc)}), 409
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 500

    return jsonify({"message": "Simulation stopped.", "simulation": snapshot}), 200
