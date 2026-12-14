"""Health and Prometheus monitoring endpoints."""

from datetime import datetime, timezone

from flask import Blueprint, Response, current_app, jsonify
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from sqlalchemy import text

from app.extensions import db

health_bp = Blueprint("health", __name__)


@health_bp.route("/health", methods=["GET"])
def health_check():
    """Verify application readiness and SQLite/database connectivity."""
    db_status = "connected"
    http_status = 200
    try:
        db.session.execute(text("SELECT 1"))
    except Exception:
        current_app.logger.exception(
            "Database connectivity check failed",
            extra={"event": "database_health_failure"},
        )
        db_status = "disconnected"
        http_status = 503

    return (
        jsonify(
            {
                "status": "healthy" if http_status == 200 else "unhealthy",
                "application": "up",
                "database": db_status,
                "checks": {
                    "application": "up",
                    "database": db_status,
                },
                "service": current_app.config.get("APP_NAME", "GT3 RaceOps API"),
                "version": current_app.config.get("APP_VERSION", "0.2.0"),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        ),
        http_status,
    )


@health_bp.route("/health/live", methods=["GET"])
def liveness_check():
    """Verify Flask application process availability independent of database state."""
    return (
        jsonify(
            {
                "status": "alive",
                "application": "up",
                "service": current_app.config.get("APP_NAME", "GT3 RaceOps API"),
                "version": current_app.config.get("APP_VERSION", "0.2.0"),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        ),
        200,
    )


@health_bp.route("/metrics", methods=["GET"])
def prometheus_metrics():
    """Expose Prometheus-compatible metrics."""
    metrics = current_app.extensions["prometheus_metrics"]
    payload = generate_latest(metrics["registry"])
    return Response(payload, status=200, mimetype=CONTENT_TYPE_LATEST)
