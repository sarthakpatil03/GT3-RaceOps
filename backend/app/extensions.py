"""Flask extensions and Prometheus metrics registry."""

from typing import Dict, Any

from flask import Flask
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram

db = SQLAlchemy()
cors = CORS()


def init_metrics(app: Flask) -> Dict[str, Any]:
    """Create an isolated Prometheus CollectorRegistry for this Flask app instance."""
    registry = CollectorRegistry()
    metrics = {
        "registry": registry,
        "http_requests_total": Counter(
            "raceops_http_requests_total",
            "Total HTTP requests processed by GT3 RaceOps API",
            ["method", "endpoint", "status"],
            registry=registry,
        ),
        "http_request_duration_seconds": Histogram(
            "raceops_http_request_duration_seconds",
            "HTTP request latency in seconds",
            ["method", "endpoint"],
            registry=registry,
        ),
        "telemetry_records_ingested_total": Counter(
            "raceops_telemetry_records_ingested_total",
            "Total telemetry samples ingested for APEX-01",
            registry=registry,
        ),
        "active_races": Gauge(
            "raceops_active_races",
            "Number of currently active race sessions (0 or 1)",
            registry=registry,
        ),
    }
    app.extensions["prometheus_metrics"] = metrics
    return metrics
