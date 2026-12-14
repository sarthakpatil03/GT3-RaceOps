"""Tests for structured JSON logging and /health vs /health/live distinction."""

import json
import logging

from sqlalchemy.exc import OperationalError


def test_health_distinguishes_application_from_database(client, monkeypatch):
    """GET /health reports application=up even when database is disconnected, and /health/live stays 200."""
    ok_health = client.get("/health").get_json()
    assert ok_health["application"] == "up"
    assert ok_health["database"] == "connected"
    assert ok_health["checks"] == {"application": "up", "database": "connected"}

    from app.extensions import db

    def _broken_execute(*args, **kwargs):
        raise OperationalError("SELECT 1", {}, Exception("db_down"))

    monkeypatch.setattr(db.session, "execute", _broken_execute)

    degraded = client.get("/health")
    assert degraded.status_code == 503
    degraded_data = degraded.get_json()
    assert degraded_data["status"] == "unhealthy"
    assert degraded_data["application"] == "up"
    assert degraded_data["database"] == "disconnected"
    assert degraded_data["checks"] == {"application": "up", "database": "disconnected"}

    live = client.get("/health/live")
    assert live.status_code == 200
    live_data = live.get_json()
    assert live_data["status"] == "alive"
    assert live_data["application"] == "up"


def test_structured_json_logging_for_race_telemetry_and_errors(app, client, capsys):
    """Structured JSON logs emit valid JSON events to stdout without exposing secrets."""
    # Ensure handler stream points to current pytest-captured sys.stdout
    import sys

    for handler in app.logger.handlers:
        if getattr(handler, "_raceops_json_handler", False):
            handler.stream = sys.stdout

    client.post("/api/race/start", json={"name": "Logging Race"})
    client.post("/api/telemetry", json={"speed_kmh": 999.0})
    client.post("/api/race/finish")
    client.get("/api/unknown-route")

    captured = capsys.readouterr().out
    lines = [line for line in captured.splitlines() if line.strip()]
    parsed = [json.loads(line) for line in lines]
    events = [item.get("event") for item in parsed]

    assert "race_started" in events
    assert "telemetry_ingestion_error" in events
    assert "race_finished" in events
    assert "api_client_error" in events

    assert app.config["SECRET_KEY"] not in captured
    assert "SQLALCHEMY_DATABASE_URI" not in captured
