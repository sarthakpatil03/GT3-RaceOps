"""Tests for team and vehicle specification APIs."""


def test_get_team(client):
    """Verify GET /api/team returns Apex Motorsport information."""
    response = client.get("/api/team")
    assert response.status_code == 200

    data = response.get_json()
    assert data["name"] == "Apex Motorsport"
    assert data["car_id"] == "APEX-01"
    assert data["category"] == "GT3 Endurance"


def test_get_car(client):
    """Verify GET /api/car returns APEX-01 specifications."""
    response = client.get("/api/car")
    assert response.status_code == 200

    data = response.get_json()
    assert data["car_id"] == "APEX-01"
    assert data["team"] == "Apex Motorsport"
    assert data["fuel_capacity_litres"] == 120.0
    assert data["max_rpm"] == 8500
