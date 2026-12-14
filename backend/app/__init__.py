"""Flask application factory for GT3 RaceOps."""

import os
import time
from typing import Any, Dict, Optional

from flask import Flask, g, jsonify, request

from app.config import CONFIG_MAP
from app.extensions import cors, db, init_metrics
from app.logging_config import configure_logging
from app.routes.health import health_bp
from app.routes.race import race_bp
from app.routes.simulation import simulation_bp
from app.routes.strategy import strategy_bp
from app.routes.team import team_bp
from app.routes.telemetry import telemetry_bp
from app.services.simulation_service import SimulationManager


def create_app(
    config_name: Optional[str] = None,
    config_overrides: Optional[Dict[str, Any]] = None,
) -> Flask:
    """Create and configure the GT3 RaceOps Flask application."""
    env_name = config_name or os.environ.get("FLASK_ENV", "development")
    config_cls = CONFIG_MAP.get(env_name, CONFIG_MAP["development"])

    app = Flask(__name__)
    app.config.from_object(config_cls)
    if config_overrides:
        app.config.update(config_overrides)

    configure_logging(app)
    db.init_app(app)
    cors.init_app(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})
    metrics = init_metrics(app)
    app.extensions["simulation_manager"] = SimulationManager(
        app=app,
        backend_url=app.config.get("SIMULATOR_BACKEND_URL"),
    )

    app.register_blueprint(health_bp)
    app.register_blueprint(team_bp)
    app.register_blueprint(race_bp)
    app.register_blueprint(telemetry_bp)
    app.register_blueprint(simulation_bp)
    app.register_blueprint(strategy_bp)

    @app.before_request
    def _start_timer() -> None:
        g.request_start_time = time.perf_counter()

    @app.after_request
    def _record_request_metrics(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")

        endpoint = request.endpoint or request.path
        elapsed = max(time.perf_counter() - getattr(g, "request_start_time", time.perf_counter()), 0.0)
        if endpoint != "health.prometheus_metrics":
            metrics["http_requests_total"].labels(
                method=request.method,
                endpoint=endpoint,
                status=str(response.status_code),
            ).inc()
            metrics["http_request_duration_seconds"].labels(
                method=request.method,
                endpoint=endpoint,
            ).observe(elapsed)

        if response.status_code >= 500:
            app.logger.error(
                "API server error",
                extra={
                    "event": "api_server_error",
                    "method": request.method,
                    "path": request.path,
                    "status_code": response.status_code,
                    "duration_ms": round(elapsed * 1000.0, 2),
                },
            )
        elif response.status_code >= 400:
            app.logger.warning(
                "API client error",
                extra={
                    "event": "api_client_error",
                    "method": request.method,
                    "path": request.path,
                    "status_code": response.status_code,
                    "duration_ms": round(elapsed * 1000.0, 2),
                },
            )
        return response

    @app.errorhandler(404)
    def _not_found(error):
        return jsonify({"error": "Resource not found."}), 404

    @app.errorhandler(405)
    def _method_not_allowed(error):
        return jsonify({"error": "Method not allowed."}), 405

    @app.errorhandler(500)
    def _internal_error(error):
        app.logger.exception(
            "Unhandled internal server error",
            extra={"event": "unhandled_exception", "path": request.path},
        )
        return jsonify({"error": "Internal server error."}), 500

    with app.app_context():
        # Import models so SQLAlchemy metadata includes all tables before create_all
        from app import models  # noqa: F401
        from app.models.race import Race

        db.create_all()
        active_count = Race.query.filter_by(status="active").count()
        metrics["active_races"].set(active_count)

    return app
