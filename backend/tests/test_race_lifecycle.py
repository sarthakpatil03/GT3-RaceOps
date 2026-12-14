"""Tests for race lifecycle management endpoints."""


def test_no_active_race_initially(client):
    """GET /api/race/current returns 404 when no race is active."""
    response = client.get("/api/race/current")
    assert response.status_code == 404
    assert response.get_json()["active"] is False


def test_start_get_and_finish_race(client):
    """Verify starting, inspecting, preventing duplicates, and finishing a race."""
    start_resp = client.post(
        "/api/race/start",
        json={"name": "Spa 6H Test", "track_name": "Circuit de Spa-Francorchamps"},
    )
    assert start_resp.status_code == 201
    race = start_resp.get_json()["race"]
    assert race["status"] == "active"
    assert race["car_id"] == "APEX-01"

    # Prevent multiple simultaneous active races
    duplicate_resp = client.post("/api/race/start", json={"name": "Second Race"})
    assert duplicate_resp.status_code == 409

    # Current race returns active status
    current_resp = client.get("/api/race/current")
    assert current_resp.status_code == 200
    current_data = current_resp.get_json()
    assert current_data["active"] is True
    assert current_data["race"]["id"] == race["id"]

    # Finish active race
    finish_resp = client.post("/api/race/finish")
    assert finish_resp.status_code == 200
    finished_race = finish_resp.get_json()["race"]
    assert finished_race["status"] == "finished"
    assert finished_race["finished_at"] is not None

    # Finishing again when none active returns 404
    finish_again = client.post("/api/race/finish")
    assert finish_again.status_code == 404

    # Starting a new race after finishing is allowed
    restart_resp = client.post("/api/race/start", json={"name": "Second Stint"})
    assert restart_resp.status_code == 201
