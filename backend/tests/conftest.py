"""Pytest fixtures using an isolated temporary SQLite database per test."""

import sys
from pathlib import Path

import pytest

# Ensure backend/ is importable regardless of pytest working directory
BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402


@pytest.fixture()
def app(tmp_path):
    """Create a Flask app backed by a temporary SQLite file."""
    db_file = tmp_path / "test_raceops.db"
    test_app = create_app(
        config_name="testing",
        config_overrides={
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{db_file.as_posix()}",
        },
    )

    yield test_app

    with test_app.app_context():
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


@pytest.fixture()
def client(app):
    """Provide a Flask test client."""
    return app.test_client()


@pytest.fixture()
def sample_telemetry_payload():
    """Return a valid telemetry payload for APEX-01."""
    return {
        "speed_kmh": 245.5,
        "rpm": 7400,
        "gear": 5,
        "throttle_percent": 92.0,
        "brake_percent": 0.0,
        "front_left_tyre_temp": 88.5,
        "front_right_tyre_temp": 90.0,
        "rear_left_tyre_temp": 86.0,
        "rear_right_tyre_temp": 87.5,
        "brake_temp": 520.0,
        "fuel_litres": 98.4,
        "lap_number": 1,
        "lap_time_seconds": 134.82,
    }
