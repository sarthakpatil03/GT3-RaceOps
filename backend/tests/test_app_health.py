"""Tests for application startup, database schema, /health, and /metrics."""

from sqlalchemy import inspect

from app.extensions import db


def test_app_startup_and_database_tables(app):
    """Verify Flask app initializes SQLite tables for Race, Telemetry, and Lap."""
    assert app is not None
    assert app.config["TESTING"] is True

    with app.app_context():
        inspector = inspect(db.engine)
        table_names = set(inspector.get_table_names())
        assert {"races", "telemetry", "laps"}.issubset(table_names)


def test_health_endpoint(client):
    """Verify GET /health reports healthy status and database connectivity."""
    response = client.get("/health")
    assert response.status_code == 200

    data = response.get_json()
    assert data["status"] == "healthy"
    assert data["database"] == "connected"
    assert data["service"] == "GT3 RaceOps API"


def test_metrics_endpoint(client):
    """Verify GET /metrics exposes Prometheus metrics after API traffic."""
    client.get("/api/team")
    response = client.get("/metrics")
    assert response.status_code == 200

    body = response.data.decode("utf-8")
    assert "raceops_http_requests_total" in body
    assert "raceops_http_request_duration_seconds" in body
    assert "raceops_telemetry_records_ingested_total" in body
    assert "raceops_active_races" in body
