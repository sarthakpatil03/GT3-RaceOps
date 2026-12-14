"""Tests for the Pandas and NumPy telemetry analytics foundation."""

from app.services.analytics_service import (
    calculate_average_rpm,
    calculate_average_speed,
    calculate_average_tyre_temperature,
    calculate_fuel_consumption,
    calculate_max_speed,
    compute_basic_analytics,
)


def test_analytics_empty_records():
    """Analytics functions return safe zero defaults for empty telemetry sets."""
    summary = compute_basic_analytics([])
    assert summary["sample_count"] == 0
    assert summary["average_speed_kmh"] == 0.0
    assert summary["max_speed_kmh"] == 0.0
    assert summary["average_rpm"] == 0.0
    assert summary["fuel_consumption"]["total_fuel_consumed_litres"] == 0.0
    assert summary["average_tyre_temperature_c"]["overall"] == 0.0


def test_analytics_unit_calculations():
    """Verify Pandas/NumPy calculations on deterministic telemetry samples."""
    records = [
        {
            "speed_kmh": 200.0,
            "rpm": 6000,
            "fuel_litres": 100.0,
            "lap_number": 1,
            "front_left_tyre_temp": 80.0,
            "front_right_tyre_temp": 82.0,
            "rear_left_tyre_temp": 78.0,
            "rear_right_tyre_temp": 80.0,
            "recorded_at": "2026-12-13T10:00:00+00:00",
        },
        {
            "speed_kmh": 260.0,
            "rpm": 8000,
            "fuel_litres": 97.5,
            "lap_number": 1,
            "front_left_tyre_temp": 90.0,
            "front_right_tyre_temp": 92.0,
            "rear_left_tyre_temp": 88.0,
            "rear_right_tyre_temp": 90.0,
            "recorded_at": "2026-12-13T10:01:00+00:00",
        },
        {
            "speed_kmh": 230.0,
            "rpm": 7000,
            "fuel_litres": 95.0,
            "lap_number": 2,
            "front_left_tyre_temp": 85.0,
            "front_right_tyre_temp": 87.0,
            "rear_left_tyre_temp": 83.0,
            "rear_right_tyre_temp": 85.0,
            "recorded_at": "2026-12-13T10:02:00+00:00",
        },
    ]

    assert calculate_average_speed(records) == 230.0
    assert calculate_max_speed(records) == 260.0
    assert calculate_average_rpm(records) == 7000.0

    fuel = calculate_fuel_consumption(records)
    assert fuel["start_fuel_litres"] == 100.0
    assert fuel["current_fuel_litres"] == 95.0
    assert fuel["total_fuel_consumed_litres"] == 5.0
    assert fuel["avg_fuel_consumed_per_lap_litres"] == 2.5

    tyres = calculate_average_tyre_temperature(records)
    assert tyres["front_left"] == 85.0
    assert tyres["front_right"] == 87.0
    assert tyres["rear_left"] == 83.0
    assert tyres["rear_right"] == 85.0
    assert tyres["overall"] == 85.0


def test_analytics_summary_endpoint(client, sample_telemetry_payload):
    """Verify GET /api/analytics/summary returns analytics for stored race telemetry."""
    client.post("/api/race/start", json={"name": "Analytics Endpoint Race"})
    client.post("/api/telemetry", json=dict(sample_telemetry_payload, speed_kmh=220.0, rpm=7000, fuel_litres=100.0))
    client.post("/api/telemetry", json=dict(sample_telemetry_payload, speed_kmh=260.0, rpm=7800, fuel_litres=97.0))

    response = client.get("/api/analytics/summary")
    assert response.status_code == 200
    analytics = response.get_json()["analytics"]
    assert analytics["sample_count"] == 2
    assert analytics["average_speed_kmh"] == 240.0
    assert analytics["max_speed_kmh"] == 260.0
    assert analytics["average_rpm"] == 7400.0
    assert analytics["fuel_consumption"]["total_fuel_consumed_litres"] == 3.0
