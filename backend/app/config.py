"""Application configuration for GT3 RaceOps backend (Python 3.9 compatible)."""

import os
import secrets
from pathlib import Path
from typing import Dict, List, Type

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
INSTANCE_DIR = BACKEND_DIR / "instance"

# Load backend/.env if present without overriding existing environment variables
load_dotenv(BACKEND_DIR / ".env")


def _default_sqlite_uri() -> str:
    """Build a Windows-safe SQLite URI inside backend/instance/."""
    INSTANCE_DIR.mkdir(parents=True, exist_ok=True)
    db_path = (INSTANCE_DIR / "raceops.db").as_posix()
    return f"sqlite:///{db_path}"


def _parse_cors_origins(raw_origins: str) -> List[str]:
    """Parse comma-separated CORS origins."""
    origins = [origin.strip() for origin in raw_origins.split(",") if origin.strip()]
    return origins or ["http://localhost:5173"]


class BaseConfig:
    """Shared base configuration."""

    SECRET_KEY: str = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    SQLALCHEMY_DATABASE_URI: str = os.environ.get("DATABASE_URL") or _default_sqlite_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS: bool = False
    CORS_ORIGINS: List[str] = _parse_cors_origins(
        os.environ.get("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    )
    JSON_SORT_KEYS: bool = False
    APP_NAME: str = "GT3 RaceOps API"
    APP_VERSION: str = "0.2.0"


class DevelopmentConfig(BaseConfig):
    """Local Windows development configuration."""

    DEBUG: bool = os.environ.get("FLASK_DEBUG", "false").lower() == "true"


class TestingConfig(BaseConfig):
    """Isolated testing configuration."""

    TESTING: bool = True
    SQLALCHEMY_DATABASE_URI: str = "sqlite:///:memory:"


class ProductionConfig(BaseConfig):
    """Production configuration."""

    DEBUG: bool = False


CONFIG_MAP: Dict[str, Type[BaseConfig]] = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
