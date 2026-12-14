"""TDD tests for backend validation, edge cases, and security hardening."""

import sys
from pathlib import Path

import pytest
from sqlalchemy.exc import OperationalError

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.services.analytics_service import calculate_fuel_consumption  # noqa: E402
from simulator.client import RaceOpsApiClient  # noqa: E402


def test_race_start_rejects_malformed_json_and_oversized_fields(client):
    """POST /api/race/start rejects malformed JSON and names exceeding 120 chars."""
    malformed = client.post(
        "/api/race/start",
        data="{invalid-json",
        content_type="application/json",
    )
    assert malformed.status_code == 400

    oversized = client.post(
        "/api/race/start",
        json={"name": "A" * 121, "track_name": "Spa"},
    )
    assert oversized.status_code == 400


def test_race_start_rejects_whitespace_non_dict_and_non_string_fields(client):
    """POST /api/race/start rejects JSON arrays, blank strings, and numeric names."""
    assert client.post("/api/race/start", json=["invalid"]).status_code == 400
    assert client.post("/api/race/start", json={"name": "   "}).status_code == 400
    assert client.post("/api/race/start", json={"track_name": 12345}).status_code == 400


def test_telemetry_rejects_simultaneous_heavy_throttle_and_brake(client, sample_telemetry_payload):
    """POST /api/telemetry rejects physically invalid >50% throttle + >50% brake overlap."""
    client.post("/api/race/start", json={})
    conflicting = dict(sample_telemetry_payload, throttle_percent=85.0, brake_percent=80.0)
    resp = client.post("/api/telemetry", json=conflicting)
    assert resp.status_code == 400
    assert any("throttle_percent" in err and "brake_percent" in err for err in resp.get_json()["details"])


def test_telemetry_rejects_non_finite_fractional_int_and_boundary_violations(client, sample_telemetry_payload):
    """POST /api/telemetry rejects non-object JSON, NaN/Inf, fractional ints, and boundary violations."""
    client.post("/api/race/start", json={})

    # Non-dict JSON array
    assert client.post("/api/telemetry", json=[1, 2, 3]).status_code == 400

    # Non-finite string/NaN
    nan_resp = client.post(
        "/api/telemetry",
        data='{"speed_kmh": NaN}',
        content_type="application/json",
    )
    assert nan_resp.status_code == 400

    # Fractional value for integer-only fields
    frac_rpm = dict(sample_telemetry_payload, rpm=7400.5)
    assert client.post("/api/telemetry", json=frac_rpm).status_code == 400

    # Out-of-bounds tyre, brake temp, gear, lap_number, and lap_time_seconds
    bounds_invalid = dict(
        sample_telemetry_payload,
        gear=7,
        front_left_tyre_temp=210.0,
        rear_right_tyre_temp=-25.0,
        brake_temp=1300.0,
        lap_number=0,
        lap_time_seconds=-1.0,
    )
    resp = client.post("/api/telemetry", json=bounds_invalid)
    assert resp.status_code == 400
    assert len(resp.get_json()["details"]) >= 6


def test_query_parameters_reject_non_positive_and_non_numeric_ids(client):
    """Telemetry query endpoints reject non-positive or non-integer query parameters."""
    client.post("/api/race/start", json={})
    assert client.get("/api/telemetry/latest?race_id=0").status_code == 400
    assert client.get("/api/telemetry/latest?race_id=abc").status_code == 400
    assert client.get("/api/telemetry/history?race_id=-1").status_code == 400
    assert client.get("/api/telemetry/history?lap_number=0").status_code == 400
    assert client.get("/api/telemetry/history?page=abc").status_code == 400
    assert client.get("/api/analytics/summary?race_id=-2").status_code == 400


def test_empty_race_and_http_error_handlers(client):
    """Verify 404/405 JSON responses and empty-dataset behavior."""
    assert client.get("/api/telemetry/latest").status_code == 404
    assert client.get("/api/analytics/summary").status_code == 404

    not_found = client.get("/api/does-not-exist")
    assert not_found.status_code == 404
    assert "error" in not_found.get_json()

    wrong_method = client.delete("/api/team")
    assert wrong_method.status_code == 405
    assert "error" in wrong_method.get_json()

    # Active race with 0 samples returns 404 on /latest and 0-count on /analytics/summary
    client.post("/api/race/start", json={})
    assert client.get("/api/telemetry/latest").status_code == 404
    summary_resp = client.get("/api/analytics/summary")
    assert summary_resp.status_code == 200
    assert summary_resp.get_json()["analytics"]["sample_count"] == 0


def test_fuel_consumption_ignores_refuel_jumps_and_handles_single_sample():
    """Analytics fuel calculation handles single sample and pit refuelling increases safely."""
    single = [{"fuel_litres": 50.0, "lap_number": 1, "recorded_at": "2026-12-13T10:00:00+00:00"}]
    single_res = calculate_fuel_consumption(single)
    assert single_res["total_fuel_consumed_litres"] == 0.0

    with_refuel = [
        {"fuel_litres": 20.0, "lap_number": 1, "recorded_at": "2026-12-13T10:00:00+00:00"},
        {"fuel_litres": 17.5, "lap_number": 1, "recorded_at": "2026-12-13T10:01:00+00:00"},
        {"fuel_litres": 100.0, "lap_number": 2, "recorded_at": "2026-12-13T10:02:00+00:00"},
        {"fuel_litres": 97.5, "lap_number": 2, "recorded_at": "2026-12-13T10:03:00+00:00"},
    ]
    refuel_res = calculate_fuel_consumption(with_refuel)
    assert refuel_res["total_fuel_consumed_litres"] == 5.0
    assert refuel_res["avg_fuel_consumed_per_lap_litres"] == 2.5


def test_simulator_client_rejects_non_http_url_schemes():
    """RaceOpsApiClient blocks file:// and non-HTTP schemes."""
    with pytest.raises(ValueError, match="http:// or https://"):
        RaceOpsApiClient(base_url="file:///etc/passwd")
    with pytest.raises(ValueError, match="http:// or https://"):
        RaceOpsApiClient(base_url="ftp://127.0.0.1:5000")


def test_security_headers_and_sanitized_health_error(client, monkeypatch):
    """Responses include security headers and /health hides raw DB exception text."""
    resp = client.get("/api/team")
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "DENY"
    assert resp.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"

    def _broken_execute(*args, **kwargs):
        raise OperationalError("SELECT 1", {}, Exception("sensitive_internal_sqlite_path"))

    from app.extensions import db

    monkeypatch.setattr(db.session, "execute", _broken_execute)
    health_resp = client.get("/health")
    assert health_resp.status_code == 503
    data = health_resp.get_json()
    assert data["status"] == "unhealthy"
    assert data["database"] == "disconnected"
    assert "sensitive_internal_sqlite_path" not in str(data)

