"""Comprehensive tests for Pit Strategy and Pit Wall Decision Support."""

from datetime import datetime, timedelta, timezone

from app.extensions import db
from app.models.race import Race
from app.models.telemetry import Telemetry
from app.services.pit_strategy_service import evaluate_pit_strategy


def _seed_sample(app, race_id: int, overrides=None, recorded_at=None):
    base = {
        "speed_kmh": 220.0,
        "rpm": 7200,
        "gear": 5,
        "throttle_percent": 90.0,
        "brake_percent": 0.0,
        "front_left_tyre_temp": 86.0,
        "front_right_tyre_temp": 88.0,
        "rear_left_tyre_temp": 84.0,
        "rear_right_tyre_temp": 85.0,
        "brake_temp": 480.0,
        "fuel_litres": 95.0,
        "lap_number": 1,
        "lap_time_seconds": 135.0,
    }
    if overrides:
        base.update(overrides)

    with app.app_context():
        row = Telemetry(race_id=race_id, **base)
        if recorded_at is not None:
            row.recorded_at = recorded_at
        db.session.add(row)
        db.session.commit()
        return row.id


def _create_active_race(client, name="Pit Strategy Test Race"):
    resp = client.post("/api/race/start", json={"name": name, "track_name": "Spa-Francorchamps"})
    assert resp.status_code == 201
    return resp.get_json()["race"]["id"]


def test_insufficient_data_with_no_race_and_with_zero_completed_laps(app, client):
    """When no race exists or < 1 completed lap exists, return Insufficient data without fabricating."""
    empty_resp = client.get("/api/strategy/pit")
    assert empty_resp.status_code == 200
    empty_data = empty_resp.get_json()
    assert empty_data["race_condition"] == "NO_RACE"
    assert empty_data["fuel_strategy"]["status"] == "INSUFFICIENT_DATA"
    assert empty_data["progress"]["remaining_distance_known"] is False

    race_id = _create_active_race(client)
    # Single sample on lap 1 => 0 completed laps => fuel endurance must not be fabricated
    _seed_sample(app, race_id, {"lap_number": 1, "fuel_litres": 98.0})

    res = client.get("/api/strategy/pit")
    assert res.status_code == 200
    data = res.get_json()
    assert data["fuel_strategy"]["status"] == "INSUFFICIENT_DATA"
    assert data["fuel_strategy"]["avg_fuel_per_lap_litres"] is None
    assert data["fuel_strategy"]["estimated_laps_remaining"] is None
    assert data["progress"]["remaining_distance_known"] is False
    assert data["progress"]["remaining_laps"] is None
    assert data["recommendation"]["auto_pit_executed"] is False
    assert data["tyre_strategy"]["wear_measured"] is False


def test_stay_out_and_fuel_endurance_calculation(app, client):
    """Nominal fresh telemetry across completed laps produces STAY OUT and accurate fuel endurance."""
    race_id = _create_active_race(client)
    t0 = datetime.now(timezone.utc) - timedelta(seconds=10)
    # Lap 1 start 100.0 -> Lap 2 start 97.5 -> Lap 3 start 95.0 (2 completed laps, 2.5 L/lap)
    _seed_sample(app, race_id, {"lap_number": 1, "fuel_litres": 100.0}, recorded_at=t0)
    _seed_sample(app, race_id, {"lap_number": 2, "fuel_litres": 97.5}, recorded_at=t0 + timedelta(seconds=3))
    _seed_sample(app, race_id, {"lap_number": 3, "fuel_litres": 95.0}, recorded_at=t0 + timedelta(seconds=6))

    resp = client.get("/api/strategy/pit?target_laps=10")
    assert resp.status_code == 200
    data = resp.get_json()

    assert data["recommendation"]["decision"] == "STAY OUT"
    assert data["recommendation"]["urgency"] == "NONE"
    assert data["recommendation"]["observed_values"]["fuel_litres"] == 95.0
    assert data["fuel_strategy"]["status"] == "ESTIMATED"
    assert data["fuel_strategy"]["avg_fuel_per_lap_litres"] == 2.5
    assert data["fuel_strategy"]["estimated_laps_remaining"] == 38.0
    assert data["progress"]["completed_laps"] == 2
    assert data["progress"]["remaining_laps"] == 8
    assert data["progress"]["remaining_distance_known"] is True


def test_monitor_recommendation_on_warming_tyres_or_brakes(app, client):
    """Elevated (not yet warning) tyre or brake temps trigger MONITOR with observed reason."""
    race_id = _create_active_race(client)
    _seed_sample(
        app,
        race_id,
        {
            "lap_number": 1,
            "front_right_tyre_temp": 101.5,
            "brake_temp": 695.0,
            "fuel_litres": 85.0,
        },
    )

    data = client.get("/api/strategy/pit").get_json()
    assert data["recommendation"]["decision"] == "MONITOR"
    assert data["recommendation"]["urgency"] == "LOW"
    joined = " ".join(data["recommendation"]["reasons"])
    assert "101.5" in joined
    assert "695.0" in joined


def test_consider_pit_stop_on_tyre_overheating_or_brake_overheating(app, client):
    """Warning-level tyre (>105 C) or brake (>720 C) triggers CONSIDER PIT STOP."""
    race_id = _create_active_race(client)
    _seed_sample(
        app,
        race_id,
        {
            "lap_number": 2,
            "front_left_tyre_temp": 99.0,
            "front_right_tyre_temp": 108.4,
            "rear_left_tyre_temp": 96.0,
            "rear_right_tyre_temp": 97.0,
            "brake_temp": 540.0,
            "fuel_litres": 70.0,
        },
    )
    tyre_data = client.get("/api/strategy/pit").get_json()
    assert tyre_data["recommendation"]["decision"] == "CONSIDER PIT STOP"
    assert tyre_data["tyre_strategy"]["status"] == "WARNING"
    assert tyre_data["tyre_strategy"]["hottest_tyre"] == {"position": "front_right", "temp_c": 108.4}
    assert tyre_data["tyre_strategy"]["wear_measured"] is False
    assert "front_right" in " ".join(tyre_data["recommendation"]["reasons"])

    # Now switch to brake warning only
    _seed_sample(
        app,
        race_id,
        {
            "lap_number": 2,
            "front_right_tyre_temp": 92.0,
            "brake_temp": 755.0,
            "fuel_litres": 68.0,
        },
    )
    brake_data = client.get("/api/strategy/pit").get_json()
    assert brake_data["recommendation"]["decision"] == "CONSIDER PIT STOP"
    assert brake_data["brake_strategy"]["status"] == "WARNING"
    assert "755.0" in " ".join(brake_data["recommendation"]["reasons"])
    assert "inspection" in brake_data["recommendation"]["services"]["brake_inspection"].lower()


def test_pit_recommended_on_critical_conditions_or_combined_warnings(app, client):
    """Critical fuel (<8 L), critical tyre (>112 C), or critical brake (>800 C) triggers PIT RECOMMENDED."""
    race_id = _create_active_race(client)
    _seed_sample(
        app,
        race_id,
        {
            "lap_number": 3,
            "fuel_litres": 6.5,
            "front_right_tyre_temp": 114.2,
            "brake_temp": 825.0,
        },
    )

    data = client.get("/api/strategy/pit").get_json()
    assert data["recommendation"]["decision"] == "PIT RECOMMENDED"
    assert data["recommendation"]["urgency"] == "CRITICAL"
    assert data["recommendation"]["priority"] == "P1"
    assert data["recommendation"]["auto_pit_executed"] is False
    joined = " ".join(data["recommendation"]["reasons"])
    assert "6.50" in joined
    assert "114.2" in joined
    assert "825.0" in joined


def test_stale_telemetry_prevents_blind_pit_call(app, client):
    """Stale telemetry on an active race is flagged and caps non-critical alerts to MONITOR."""
    race_id = _create_active_race(client)
    old_ts = datetime.now(timezone.utc) - timedelta(seconds=45)
    _seed_sample(
        app,
        race_id,
        {
            "lap_number": 2,
            "front_right_tyre_temp": 109.0,
            "brake_temp": 760.0,
            "fuel_litres": 40.0,
        },
        recorded_at=old_ts,
    )

    with app.app_context():
        race = db.session.get(Race, race_id)
        result = evaluate_pit_strategy(race=race, stale_threshold_seconds=15.0)

    assert result["telemetry_freshness"]["status"] == "STALE"
    assert result["telemetry_freshness"]["age_seconds"] >= 40.0
    assert result["recommendation"]["decision"] == "MONITOR"
    assert "stale" in " ".join(result["recommendation"]["reasons"]).lower()


def test_completed_race_returns_finished_stay_out(app, client):
    """Completed race summarizes final telemetry and never recommends pitting a finished car."""
    race_id = _create_active_race(client)
    _seed_sample(app, race_id, {"lap_number": 1, "fuel_litres": 100.0})
    _seed_sample(app, race_id, {"lap_number": 2, "fuel_litres": 97.2, "front_right_tyre_temp": 106.5})
    assert client.post("/api/race/finish").status_code == 200

    data = client.get("/api/strategy/pit").get_json()
    assert data["race_condition"] == "FINISHED"
    assert data["recommendation"]["decision"] == "STAY OUT"
    assert data["recommendation"]["urgency"] == "NONE"
    assert "finished" in " ".join(data["recommendation"]["reasons"]).lower()


def test_pit_recommendation_history_persists_state_changes(app, client):
    """Strategy history stores state transitions and exposes them via /api/strategy/history."""
    race_id = _create_active_race(client)
    _seed_sample(app, race_id, {"lap_number": 1, "fuel_litres": 95.0})
    r1 = client.get("/api/strategy/pit").get_json()
    assert r1["recommendation"]["decision"] == "STAY OUT"

    # Polling again with identical state must not duplicate history rows
    client.get("/api/strategy/pit")
    hist_1 = client.get("/api/strategy/history").get_json()["history"]
    assert len(hist_1) == 1

    # Trigger tyre warning => new history row recorded
    _seed_sample(app, race_id, {"lap_number": 2, "fuel_litres": 92.2, "front_right_tyre_temp": 107.0})
    r2 = client.get("/api/strategy/pit").get_json()
    assert r2["recommendation"]["decision"] == "CONSIDER PIT STOP"

    hist_2 = client.get("/api/strategy/history").get_json()["history"]
    assert len(hist_2) == 2
    assert hist_2[0]["decision"] == "CONSIDER PIT STOP"
    assert hist_2[1]["decision"] == "STAY OUT"
