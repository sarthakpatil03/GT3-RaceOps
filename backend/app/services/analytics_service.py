"""Basic telemetry analytics foundation using Pandas and NumPy."""

from typing import Any, Dict, Iterable, List, Mapping, Union

import numpy as np
import pandas as pd

from app.models.telemetry import Telemetry

RecordInput = Union[Telemetry, Mapping[str, Any]]

TYRE_COLUMNS = [
    "front_left_tyre_temp",
    "front_right_tyre_temp",
    "rear_left_tyre_temp",
    "rear_right_tyre_temp",
]


def _records_to_dataframe(records: Iterable[RecordInput]) -> pd.DataFrame:
    """Convert Telemetry ORM objects or dicts into a clean Pandas DataFrame."""
    rows: List[Dict[str, Any]] = []
    for item in records:
        if isinstance(item, Telemetry):
            rows.append(item.to_dict())
        elif isinstance(item, Mapping):
            rows.append(dict(item))
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows)


def calculate_average_speed(records: Iterable[RecordInput]) -> float:
    """Compute mean vehicle speed in km/h."""
    df = _records_to_dataframe(records)
    if df.empty or "speed_kmh" not in df.columns:
        return 0.0
    return round(float(np.mean(df["speed_kmh"].to_numpy(dtype=float))), 2)


def calculate_max_speed(records: Iterable[RecordInput]) -> float:
    """Compute maximum vehicle speed in km/h."""
    df = _records_to_dataframe(records)
    if df.empty or "speed_kmh" not in df.columns:
        return 0.0
    return round(float(np.max(df["speed_kmh"].to_numpy(dtype=float))), 2)


def calculate_average_rpm(records: Iterable[RecordInput]) -> float:
    """Compute mean engine RPM."""
    df = _records_to_dataframe(records)
    if df.empty or "rpm" not in df.columns:
        return 0.0
    return round(float(np.mean(df["rpm"].to_numpy(dtype=float))), 2)


def calculate_fuel_consumption(records: Iterable[RecordInput]) -> Dict[str, float]:
    """Compute basic fuel consumption from ordered telemetry fuel readings."""
    df = _records_to_dataframe(records)
    if df.empty or "fuel_litres" not in df.columns:
        return {
            "start_fuel_litres": 0.0,
            "current_fuel_litres": 0.0,
            "total_fuel_consumed_litres": 0.0,
            "avg_fuel_consumed_per_lap_litres": 0.0,
        }

    if "recorded_at" in df.columns:
        df = df.sort_values(by=["recorded_at"], kind="mergesort")

    fuel_values = df["fuel_litres"].to_numpy(dtype=float)
    start_fuel = float(fuel_values[0])
    current_fuel = float(fuel_values[-1])

    # Sum only negative deltas (fuel burn) so refuelling jumps do not skew consumption
    deltas = np.diff(fuel_values)
    burned_deltas = np.where(deltas < 0.0, -deltas, 0.0)
    total_consumed = float(np.sum(burned_deltas)) if len(burned_deltas) > 0 else 0.0

    lap_count = 1
    if "lap_number" in df.columns and not df["lap_number"].empty:
        lap_count = max(int(df["lap_number"].nunique()), 1)

    avg_per_lap = total_consumed / lap_count

    return {
        "start_fuel_litres": round(start_fuel, 2),
        "current_fuel_litres": round(current_fuel, 2),
        "total_fuel_consumed_litres": round(total_consumed, 2),
        "avg_fuel_consumed_per_lap_litres": round(avg_per_lap, 2),
    }


def calculate_average_tyre_temperature(records: Iterable[RecordInput]) -> Dict[str, float]:
    """Compute per-corner and overall mean tyre temperature in degrees Celsius."""
    df = _records_to_dataframe(records)
    if df.empty or not all(col in df.columns for col in TYRE_COLUMNS):
        return {
            "front_left": 0.0,
            "front_right": 0.0,
            "rear_left": 0.0,
            "rear_right": 0.0,
            "overall": 0.0,
        }

    means = {col: round(float(np.mean(df[col].to_numpy(dtype=float))), 2) for col in TYRE_COLUMNS}
    overall = round(float(np.mean(df[TYRE_COLUMNS].to_numpy(dtype=float))), 2)

    return {
        "front_left": means["front_left_tyre_temp"],
        "front_right": means["front_right_tyre_temp"],
        "rear_left": means["rear_left_tyre_temp"],
        "rear_right": means["rear_right_tyre_temp"],
        "overall": overall,
    }


def compute_basic_analytics(records: Iterable[RecordInput]) -> Dict[str, Any]:
    """Aggregate all basic Phase 2 telemetry analytics for a race."""
    record_list = list(records)
    return {
        "sample_count": len(record_list),
        "average_speed_kmh": calculate_average_speed(record_list),
        "max_speed_kmh": calculate_max_speed(record_list),
        "average_rpm": calculate_average_rpm(record_list),
        "fuel_consumption": calculate_fuel_consumption(record_list),
        "average_tyre_temperature_c": calculate_average_tyre_temperature(record_list),
    }
