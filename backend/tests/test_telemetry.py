"""Tests for telemetry validation, persistence, and retrieval APIs."""


def test_telemetry_requires_active_race(client, sample_telemetry_payload):
    """POST /api/telemetry rejects telemetry when no race is active."""
    response = client.post("/api/telemetry", json=sample_telemetry_payload)
    assert response.status_code == 409


def test_telemetry_validation_rejects_invalid_payloads(client, sample_telemetry_payload):
    """POST /api/telemetry rejects missing fields, booleans, strings, and out-of-range values."""
    client.post("/api/race/start", json={})

    # Malformed / non-JSON
    resp_empty = client.post("/api/telemetry", data="not-json", content_type="application/json")
    assert resp_empty.status_code == 400

    # Missing field
    missing = dict(sample_telemetry_payload)
    del missing["rpm"]
    resp_missing = client.post("/api/telemetry", json=missing)
    assert resp_missing.status_code == 400
    assert "details" in resp_missing.get_json()

    # Boolean disguised as int
    bool_payload = dict(sample_telemetry_payload, gear=True)
    resp_bool = client.post("/api/telemetry", json=bool_payload)
    assert resp_bool.status_code == 400

    # Out-of-range values
    oob_payload = dict(sample_telemetry_payload, speed_kmh=420.0, fuel_litres=-5.0)
    resp_oob = client.post("/api/telemetry", json=oob_payload)
    assert resp_oob.status_code == 400


def test_telemetry_storage_latest_and_history_pagination(client, sample_telemetry_payload):
    """Verify telemetry persistence, lap upsert, /latest, and paginated /history."""
    client.post("/api/race/start", json={"name": "Telemetry Test Race"})

    # Post 3 records across 2 laps
    samples = [
        dict(sample_telemetry_payload, speed_kmh=210.0, fuel_litres=100.0, lap_number=1, lap_time_seconds=135.0),
        dict(sample_telemetry_payload, speed_kmh=250.0, fuel_litres=98.0, lap_number=1, lap_time_seconds=134.2),
        dict(sample_telemetry_payload, speed_kmh=265.0, fuel_litres=95.5, lap_number=2, lap_time_seconds=133.5),
    ]
    for item in samples:
        res = client.post("/api/telemetry", json=item)
        assert res.status_code == 201
        assert res.get_json()["telemetry"]["race_id"] == 1

    # Check latest
    latest_resp = client.get("/api/telemetry/latest")
    assert latest_resp.status_code == 200
    latest = latest_resp.get_json()["telemetry"]
    assert latest["speed_kmh"] == 265.0
    assert latest["lap_number"] == 2

    # Check pagination
    page1 = client.get("/api/telemetry/history?page=1&per_page=2")
    assert page1.status_code == 200
    page1_data = page1.get_json()
    assert len(page1_data["items"]) == 2
    assert page1_data["pagination"]["total"] == 3
    assert page1_data["pagination"]["pages"] == 2
    assert page1_data["pagination"]["has_next"] is True

    page2 = client.get("/api/telemetry/history?page=2&per_page=2")
    assert page2.status_code == 200
    assert len(page2.get_json()["items"]) == 1

    # Filter by lap_number
    lap1_resp = client.get("/api/telemetry/history?lap_number=1")
    assert lap1_resp.status_code == 200
    assert lap1_resp.get_json()["pagination"]["total"] == 2

    # Invalid pagination parameters rejected
    bad_page = client.get("/api/telemetry/history?page=0&per_page=500")
    assert bad_page.status_code == 400
