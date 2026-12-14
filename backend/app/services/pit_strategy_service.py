"""Deterministic Pit Strategy and Pit Wall Decision Support service (Python 3.9 compatible)."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from flask import current_app

from app.extensions import db
from app.models.lap import Lap
from app.models.pit_recommendation import PitRecommendation
from app.models.race import Race
from app.models.telemetry import Telemetry

# Documented GT3 operating thresholds aligned with PROJECT_REQUIREMENTS.md & CAR_SPECS
TYRE_ELEVATED_C = 98.0
TYRE_WARNING_C = 105.0
TYRE_CRITICAL_C = 112.0

BRAKE_ELEVATED_C = 680.0
BRAKE_WARNING_C = 720.0
BRAKE_CRITICAL_C = 800.0

FUEL_WARNING_LITRES = 15.0
FUEL_CRITICAL_LITRES = 8.0

DEFAULT_STALE_SECONDS = 15.0

TYRE_LABELS = {
    "front_left_tyre_temp": "front_left",
    "front_right_tyre_temp": "front_right",
    "rear_left_tyre_temp": "rear_left",
    "rear_right_tyre_temp": "rear_right",
}


def _as_utc(dt: Optional[datetime]) -> Optional[datetime]:
    """Ensure datetime is timezone-aware UTC (SQLite often returns naive datetimes)."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _hottest_tyre(latest: Telemetry) -> Tuple[str, float]:
    """Return (position_label, temperature_c) for the hottest individual tyre."""
    corners = {
        label: float(getattr(latest, field))
        for field, label in TYRE_LABELS.items()
    }
    hottest_pos = max(corners, key=lambda key: corners[key])
    return hottest_pos, round(corners[hottest_pos], 2)


def _evaluate_freshness(
    latest: Optional[Telemetry],
    race_status: str,
    now_utc: datetime,
    stale_threshold_seconds: float,
) -> Dict[str, Any]:
    """Evaluate telemetry recency relative to current UTC time."""
    if latest is None or latest.recorded_at is None:
        return {
            "status": "NO_DATA",
            "age_seconds": None,
            "recorded_at": None,
            "stale_threshold_seconds": stale_threshold_seconds,
        }

    recorded = _as_utc(latest.recorded_at)
    age_seconds = round(max((now_utc - recorded).total_seconds(), 0.0), 2)
    is_stale = race_status == "active" and age_seconds > stale_threshold_seconds
    return {
        "status": "STALE" if is_stale else "FRESH",
        "age_seconds": age_seconds,
        "recorded_at": recorded.isoformat(),
        "stale_threshold_seconds": stale_threshold_seconds,
    }


def _evaluate_fuel_strategy(
    race: Race,
    records: List[Telemetry],
    laps: List[Lap],
    target_total_laps: Optional[int],
) -> Dict[str, Any]:
    """Calculate fuel consumption & endurance only when sufficient completed-lap data exists."""
    if not records:
        return {
            "status": "INSUFFICIENT_DATA",
            "fuel_remaining_litres": None,
            "avg_fuel_per_lap_litres": None,
            "estimated_laps_remaining": None,
            "conservation_recommended": False,
            "is_estimate": True,
            "note": "Insufficient data: no telemetry samples recorded for this race.",
        }

    latest = records[-1]
    current_fuel = round(float(latest.fuel_litres), 2)
    highest_lap_seen = max(int(r.lap_number) for r in records)

    # A lap is considered completed if the car has moved onto a subsequent lap,
    # or if the race is finished with at least one lap recorded.
    completed_laps_count = max(highest_lap_seen - 1, 0)
    if race.status == "finished" and len(laps) >= 1:
        completed_laps_count = max(completed_laps_count, len(laps))

    if completed_laps_count < 1:
        return {
            "status": "INSUFFICIENT_DATA",
            "fuel_remaining_litres": current_fuel,
            "avg_fuel_per_lap_litres": None,
            "estimated_laps_remaining": None,
            "conservation_recommended": current_fuel < FUEL_WARNING_LITRES,
            "is_estimate": True,
            "note": (
                f"Insufficient data: {current_fuel:.2f} L remaining on Lap {latest.lap_number}, "
                "need at least 1 completed lap to estimate fuel burn per lap."
            ),
        }

    # Measure negative fuel deltas only across completed-lap boundary or full record set
    if race.status == "finished":
        completed_records = records
    else:
        completed_records = [r for r in records if int(r.lap_number) <= completed_laps_count]
        # Include first sample of the next lap to capture end-of-lap fuel burn accurately
        next_lap_samples = [r for r in records if int(r.lap_number) == completed_laps_count + 1]
        if next_lap_samples:
            completed_records = completed_records + [next_lap_samples[0]]

    fuel_values = np.array([float(r.fuel_litres) for r in completed_records], dtype=float)
    deltas = np.diff(fuel_values)
    burned = float(np.sum(np.where(deltas < 0.0, -deltas, 0.0))) if len(deltas) > 0 else 0.0

    if burned <= 0.0:
        return {
            "status": "INSUFFICIENT_DATA",
            "fuel_remaining_litres": current_fuel,
            "avg_fuel_per_lap_litres": None,
            "estimated_laps_remaining": None,
            "conservation_recommended": current_fuel < FUEL_WARNING_LITRES,
            "is_estimate": True,
            "note": "Insufficient data: zero measurable fuel burn across completed lap samples.",
        }

    avg_per_lap = round(burned / completed_laps_count, 3)
    est_laps_remaining = round(current_fuel / avg_per_lap, 2) if avg_per_lap > 0 else None

    conservation = False
    note = f"Estimated from {completed_laps_count} completed lap(s) at {avg_per_lap:.2f} L/lap."
    if target_total_laps is not None and est_laps_remaining is not None:
        remaining_laps = max(target_total_laps - completed_laps_count, 0)
        if remaining_laps > 0 and est_laps_remaining < remaining_laps + 0.5:
            conservation = True
            note += (
                f" Estimated endurance ({est_laps_remaining:.2f} laps) is tight against "
                f"{remaining_laps} remaining lap(s); fuel conservation recommended."
            )
    elif current_fuel < FUEL_WARNING_LITRES:
        conservation = True
        note += " Fuel reserve below 15.0 L; fuel conservation advised."

    return {
        "status": "ESTIMATED",
        "fuel_remaining_litres": current_fuel,
        "avg_fuel_per_lap_litres": round(avg_per_lap, 2),
        "estimated_laps_remaining": est_laps_remaining,
        "conservation_recommended": conservation,
        "is_estimate": True,
        "note": note,
    }


def _evaluate_tyre_strategy(latest: Optional[Telemetry]) -> Dict[str, Any]:
    """Evaluate per-corner tyre temperatures without fabricating tyre wear."""
    if latest is None:
        return {
            "status": "INSUFFICIENT_DATA",
            "hottest_tyre": None,
            "temps_c": None,
            "wear_measured": False,
            "summary": "Insufficient data: no tyre temperature readings available.",
        }

    hottest_pos, hottest_temp = _hottest_tyre(latest)
    temps = {
        "front_left": round(float(latest.front_left_tyre_temp), 2),
        "front_right": round(float(latest.front_right_tyre_temp), 2),
        "rear_left": round(float(latest.rear_left_tyre_temp), 2),
        "rear_right": round(float(latest.rear_right_tyre_temp), 2),
    }

    if hottest_temp > TYRE_CRITICAL_C:
        status = "CRITICAL"
        summary = (
            f"Critical tyre overheating: {hottest_pos} at {hottest_temp:.1f} °C "
            f"(> {TYRE_CRITICAL_C:.1f} °C). Tyre wear is not measured."
        )
    elif hottest_temp > TYRE_WARNING_C:
        status = "WARNING"
        summary = (
            f"High tyre temperature: {hottest_pos} at {hottest_temp:.1f} °C "
            f"(> {TYRE_WARNING_C:.1f} °C). Manage pace/lines or plan tyre service. Tyre wear is not measured."
        )
    elif hottest_temp >= TYRE_ELEVATED_C:
        status = "ELEVATED"
        summary = (
            f"Tyre temperatures warming: {hottest_pos} at {hottest_temp:.1f} °C "
            f"(approaching {TYRE_WARNING_C:.1f} °C warning limit). Tyre wear is not measured."
        )
    else:
        status = "NORMAL"
        summary = (
            f"Tyre temperatures nominal (hottest: {hottest_pos} at {hottest_temp:.1f} °C). "
            "Tyre wear is not measured."
        )

    return {
        "status": status,
        "hottest_tyre": {"position": hottest_pos, "temp_c": hottest_temp},
        "temps_c": temps,
        "wear_measured": False,
        "summary": summary,
    }


def _evaluate_brake_strategy(latest: Optional[Telemetry]) -> Dict[str, Any]:
    """Evaluate brake temperature condition against project thresholds."""
    if latest is None:
        return {
            "status": "INSUFFICIENT_DATA",
            "brake_temp_c": None,
            "summary": "Insufficient data: no brake temperature readings available.",
        }

    brake_temp = round(float(latest.brake_temp), 2)
    if brake_temp > BRAKE_CRITICAL_C:
        status = "CRITICAL"
        summary = (
            f"Critical brake temperature at {brake_temp:.1f} °C (> {BRAKE_CRITICAL_C:.1f} °C). "
            "Immediate cooling and pit-lane brake inspection required."
        )
    elif brake_temp > BRAKE_WARNING_C:
        status = "WARNING"
        summary = (
            f"High brake temperature at {brake_temp:.1f} °C (> {BRAKE_WARNING_C:.1f} °C). "
            "Recommend lift-and-coast cooling and brake inspection at next pit stop."
        )
    elif brake_temp > BRAKE_ELEVATED_C:
        status = "ELEVATED"
        summary = (
            f"Brake temperature elevated at {brake_temp:.1f} °C (> {BRAKE_ELEVATED_C:.1f} °C). "
            "Monitor braking zones closely."
        )
    else:
        status = "NORMAL"
        summary = f"Brake temperature nominal at {brake_temp:.1f} °C."

    return {
        "status": status,
        "brake_temp_c": brake_temp,
        "summary": summary,
    }


def _resolve_known_target_laps(race: Race, explicit_target_laps: Optional[int]) -> Optional[int]:
    """Return target race laps only if explicitly supplied or known from active/recent simulation config."""
    if explicit_target_laps is not None:
        return explicit_target_laps

    sim_manager = current_app.extensions.get("simulation_manager")
    if sim_manager is not None:
        sim_status = sim_manager.get_status()
        sim_race_id = sim_status.get("race_id")
        sim_cfg = sim_status.get("config") or {}
        if sim_race_id == race.id and isinstance(sim_cfg.get("laps"), int):
            return int(sim_cfg["laps"])
    return None


def _record_history_if_needed(
    race_id: int,
    lap_number: Optional[int],
    decision: str,
    urgency: str,
    priority: str,
    race_condition: str,
    reasons: List[str],
    observed: Dict[str, Any],
) -> None:
    """Persist a pit recommendation history entry when state/reason changes."""
    reason_summary = " ".join(reasons)
    latest_entry = (
        PitRecommendation.query.filter_by(race_id=race_id)
        .order_by(PitRecommendation.id.desc())
        .first()
    )
    if (
        latest_entry is not None
        and latest_entry.decision == decision
        and latest_entry.urgency == urgency
        and latest_entry.race_condition == race_condition
        and latest_entry.reason_summary == reason_summary
    ):
        return

    hottest = observed.get("hottest_tyre") or {}
    entry = PitRecommendation(
        race_id=race_id,
        lap_number=lap_number,
        decision=decision,
        urgency=urgency,
        priority=priority,
        race_condition=race_condition,
        reason_summary=reason_summary,
        fuel_litres=observed.get("fuel_litres"),
        hottest_tyre_temp=hottest.get("temp_c"),
        brake_temp_c=observed.get("brake_temp_c"),
    )
    db.session.add(entry)
    db.session.commit()


def evaluate_pit_strategy(
    race: Optional[Race],
    target_laps: Optional[int] = None,
    stale_threshold_seconds: float = DEFAULT_STALE_SECONDS,
    now_utc: Optional[datetime] = None,
    persist_history: bool = True,
) -> Dict[str, Any]:
    """Evaluate deterministic Pit Wall strategy and decision support for a race."""
    now = now_utc or datetime.now(timezone.utc)

    if race is None:
        return {
            "race_id": None,
            "race": None,
            "race_condition": "NO_RACE",
            "telemetry_freshness": {
                "status": "NO_DATA",
                "age_seconds": None,
                "recorded_at": None,
                "stale_threshold_seconds": stale_threshold_seconds,
            },
            "progress": {
                "current_lap": None,
                "completed_laps": 0,
                "target_total_laps": target_laps,
                "remaining_laps": None,
                "remaining_distance_known": False,
            },
            "recommendation": {
                "decision": "STAY OUT",
                "urgency": "NONE",
                "priority": "P4",
                "is_advisory_only": True,
                "auto_pit_executed": False,
                "reasons": ["Insufficient data: no race session has been started."],
                "suggested_next_action": "Start a race session and stream telemetry before evaluating pit strategy.",
                "services": {
                    "tyre_service": "Insufficient data.",
                    "fuel_service": "Insufficient data.",
                    "brake_inspection": "Insufficient data.",
                },
                "observed_values": None,
            },
            "fuel_strategy": _evaluate_fuel_strategy(Race(name="none"), [], [], target_laps),
            "tyre_strategy": _evaluate_tyre_strategy(None),
            "brake_strategy": _evaluate_brake_strategy(None),
            "history": [],
        }

    records = (
        Telemetry.query.filter_by(race_id=race.id)
        .order_by(Telemetry.recorded_at.asc(), Telemetry.id.asc())
        .all()
    )
    laps = Lap.query.filter_by(race_id=race.id).order_by(Lap.lap_number.asc()).all()
    latest = records[-1] if records else None

    known_target_laps = _resolve_known_target_laps(race, target_laps)
    freshness = _evaluate_freshness(latest, race.status, now, stale_threshold_seconds)
    fuel_strategy = _evaluate_fuel_strategy(race, records, laps, known_target_laps)
    tyre_strategy = _evaluate_tyre_strategy(latest)
    brake_strategy = _evaluate_brake_strategy(latest)

    current_lap = int(latest.lap_number) if latest else None
    completed_laps = 0
    if latest is not None:
        completed_laps = max(int(latest.lap_number) - 1, 0)
        if race.status == "finished" and len(laps) >= 1:
            completed_laps = max(completed_laps, len(laps))

    remaining_laps: Optional[int] = None
    remaining_distance_known = False
    if known_target_laps is not None and latest is not None:
        if race.status == "finished":
            remaining_laps = 0
        else:
            remaining_laps = max(known_target_laps - completed_laps, 0)
        remaining_distance_known = True

    race_condition = "FINISHED" if race.status == "finished" else "ACTIVE"
    if latest is None:
        observed_values: Optional[Dict[str, Any]] = None
    else:
        observed_values = {
            "fuel_litres": round(float(latest.fuel_litres), 2),
            "brake_temp_c": brake_strategy["brake_temp_c"],
            "hottest_tyre": tyre_strategy["hottest_tyre"],
            "tyre_temps_c": tyre_strategy["temps_c"],
            "speed_kmh": round(float(latest.speed_kmh), 2),
            "lap_number": current_lap,
        }

    # --- Deterministic Decision Engine ---
    reasons: List[str] = []
    decision = "STAY OUT"
    urgency = "NONE"
    priority = "P4"
    suggested_next_action = "Continue current stint and keep standard telemetry monitoring."

    if latest is None:
        decision = "MONITOR"
        urgency = "LOW"
        priority = "P3"
        reasons.append(
            f"Race #{race.id} is {race.status}, but no telemetry samples have been ingested yet (Insufficient data)."
        )
        suggested_next_action = "Stream telemetry samples from APEX-01 before making pit decisions."
    elif race.status == "finished":
        decision = "STAY OUT"
        urgency = "NONE"
        priority = "P4"
        reasons.append(
            f"Race #{race.id} is finished after {completed_laps} completed lap(s); "
            f"final fuel {observed_values['fuel_litres']:.2f} L, "
            f"hottest tyre {observed_values['hottest_tyre']['position']} at {observed_values['hottest_tyre']['temp_c']:.1f} °C, "
            f"brake {observed_values['brake_temp_c']:.1f} °C."
        )
        suggested_next_action = "No pit stop required — race session has already finished."
    else:
        fuel_litres = observed_values["fuel_litres"]
        hottest_tyre = observed_values["hottest_tyre"]
        brake_temp = observed_values["brake_temp_c"]
        est_endurance = fuel_strategy["estimated_laps_remaining"]

        critical_reasons: List[str] = []
        warning_reasons: List[str] = []
        monitor_reasons: List[str] = []

        # Fuel assessment
        if fuel_litres < FUEL_CRITICAL_LITRES:
            critical_reasons.append(
                f"Critical fuel reserve: {fuel_litres:.2f} L remaining (< {FUEL_CRITICAL_LITRES:.1f} L critical threshold)."
            )
        elif fuel_litres < FUEL_WARNING_LITRES:
            if est_endurance is not None and est_endurance <= 2.5:
                critical_reasons.append(
                    f"Low fuel ({fuel_litres:.2f} L) with only ~{est_endurance:.2f} laps estimated endurance."
                )
            else:
                warning_reasons.append(
                    f"Low fuel warning: {fuel_litres:.2f} L remaining (< {FUEL_WARNING_LITRES:.1f} L)."
                )
        elif (
            est_endurance is not None
            and remaining_laps is not None
            and remaining_laps > 0
            and est_endurance < remaining_laps
        ):
            warning_reasons.append(
                f"Estimated fuel endurance ({est_endurance:.2f} laps) is below remaining race distance ({remaining_laps} laps)."
            )
        elif fuel_strategy["conservation_recommended"]:
            monitor_reasons.append(
                f"Tight fuel margin: estimated {est_endurance:.2f} laps vs {remaining_laps} remaining lap(s)."
            )

        # Tyre thermal assessment
        if hottest_tyre["temp_c"] > TYRE_CRITICAL_C:
            critical_reasons.append(
                f"Critical tyre overheating on {hottest_tyre['position']} at {hottest_tyre['temp_c']:.1f} °C "
                f"(> {TYRE_CRITICAL_C:.1f} °C)."
            )
        elif hottest_tyre["temp_c"] > TYRE_WARNING_C:
            warning_reasons.append(
                f"Tyre overheating warning on {hottest_tyre['position']} at {hottest_tyre['temp_c']:.1f} °C "
                f"(> {TYRE_WARNING_C:.1f} °C)."
            )
        elif hottest_tyre["temp_c"] >= TYRE_ELEVATED_C:
            monitor_reasons.append(
                f"Tyre temperatures warming ({hottest_tyre['position']} at {hottest_tyre['temp_c']:.1f} °C)."
            )

        # Brake thermal assessment
        if brake_temp > BRAKE_CRITICAL_C:
            critical_reasons.append(
                f"Critical brake temperature at {brake_temp:.1f} °C (> {BRAKE_CRITICAL_C:.1f} °C)."
            )
        elif brake_temp > BRAKE_WARNING_C:
            warning_reasons.append(
                f"High brake temperature warning at {brake_temp:.1f} °C (> {BRAKE_WARNING_C:.1f} °C)."
            )
        elif brake_temp > BRAKE_ELEVATED_C:
            monitor_reasons.append(
                f"Elevated brake temperature at {brake_temp:.1f} °C (> {BRAKE_ELEVATED_C:.1f} °C)."
            )

        # Stale telemetry guard: avoid unverified pit-now calls unless critical fuel already observed
        if freshness["status"] == "STALE":
            stale_msg = (
                f"Telemetry is stale (last sample {freshness['age_seconds']:.1f}s ago; "
                f"threshold {stale_threshold_seconds:.0f}s)."
            )
            if critical_reasons and fuel_litres < FUEL_CRITICAL_LITRES:
                reasons = [stale_msg] + critical_reasons + warning_reasons
                decision = "PIT RECOMMENDED"
                urgency = "CRITICAL"
                priority = "P1"
                suggested_next_action = (
                    "Verify telemetry link immediately and prepare pit crew for urgent refuel."
                )
            else:
                reasons = [stale_msg] + critical_reasons + warning_reasons + monitor_reasons
                decision = "MONITOR"
                urgency = "LOW"
                priority = "P3"
                suggested_next_action = (
                    "Telemetry feed is stale — confirm simulator/car link before calling a pit stop."
                )
        elif critical_reasons or len(warning_reasons) >= 2:
            reasons = critical_reasons + warning_reasons + monitor_reasons
            decision = "PIT RECOMMENDED"
            urgency = "CRITICAL" if critical_reasons else "HIGH"
            priority = "P1"
            suggested_next_action = (
                "Call APEX-01 into pit lane at earliest safe opportunity for scheduled service."
            )
        elif warning_reasons:
            reasons = warning_reasons + monitor_reasons
            decision = "CONSIDER PIT STOP"
            urgency = "MEDIUM"
            priority = "P2"
            suggested_next_action = (
                "Alert pit crew to prepare for a potential stop; continue 1-lap trend check."
            )
        elif monitor_reasons:
            reasons = monitor_reasons
            decision = "MONITOR"
            urgency = "LOW"
            priority = "P3"
            suggested_next_action = (
                "Stay out and apply driver management (cooling / fuel conservation) while monitoring trends."
            )
        else:
            reasons = [
                f"All systems nominal on Lap {current_lap}: fuel {fuel_litres:.2f} L, "
                f"hottest tyre {hottest_tyre['position']} at {hottest_tyre['temp_c']:.1f} °C, "
                f"brake {brake_temp:.1f} °C."
            ]
            decision = "STAY OUT"
            urgency = "NONE"
            priority = "P4"
            suggested_next_action = "Stay out; maintain current stint plan."

    # Service-level advisory breakdown
    if latest is None:
        services = {
            "tyre_service": "Insufficient data.",
            "fuel_service": "Insufficient data.",
            "brake_inspection": "Insufficient data.",
        }
    else:
        tyre_srv = (
            f"Simulated tyre change / cooling service recommended ({tyre_strategy['hottest_tyre']['position']} "
            f"at {tyre_strategy['hottest_tyre']['temp_c']:.1f} °C; wear not measured)."
            if tyre_strategy["status"] in ("WARNING", "CRITICAL")
            else f"No tyre change required; monitor {tyre_strategy['hottest_tyre']['position']} ({tyre_strategy['hottest_tyre']['temp_c']:.1f} °C; wear not measured)."
        )
        if fuel_strategy["conservation_recommended"] or observed_values["fuel_litres"] < FUEL_WARNING_LITRES:
            fuel_srv = (
                f"Refuel recommended at stop ({observed_values['fuel_litres']:.2f} L remaining"
                + (
                    f", ~{fuel_strategy['estimated_laps_remaining']:.2f} laps est. endurance)."
                    if fuel_strategy["estimated_laps_remaining"] is not None
                    else "; endurance estimate awaiting 1 completed lap)."
                )
            )
        else:
            fuel_srv = (
                f"Fuel load sufficient ({observed_values['fuel_litres']:.2f} L remaining"
                + (
                    f", ~{fuel_strategy['estimated_laps_remaining']:.2f} laps est. endurance)."
                    if fuel_strategy["estimated_laps_remaining"] is not None
                    else "; endurance estimate awaiting 1 completed lap)."
                )
            )

        brake_srv = (
            f"Pit-lane brake cooling & duct/caliper inspection recommended ({observed_values['brake_temp_c']:.1f} °C)."
            if brake_strategy["status"] in ("WARNING", "CRITICAL")
            else f"No brake inspection required ({observed_values['brake_temp_c']:.1f} °C within limits)."
        )

        services = {
            "tyre_service": tyre_srv,
            "fuel_service": fuel_srv,
            "brake_inspection": brake_srv,
        }

    if persist_history and latest is not None:
        _record_history_if_needed(
            race_id=race.id,
            lap_number=current_lap,
            decision=decision,
            urgency=urgency,
            priority=priority,
            race_condition=race_condition,
            reasons=reasons,
            observed=observed_values,
        )

    history = [
        item.to_dict()
        for item in PitRecommendation.query.filter_by(race_id=race.id)
        .order_by(PitRecommendation.id.desc())
        .limit(15)
        .all()
    ]

    return {
        "race_id": race.id,
        "race": race.to_dict(),
        "race_condition": race_condition,
        "telemetry_freshness": freshness,
        "progress": {
            "current_lap": current_lap,
            "completed_laps": completed_laps,
            "target_total_laps": known_target_laps,
            "remaining_laps": remaining_laps,
            "remaining_distance_known": remaining_distance_known,
        },
        "recommendation": {
            "decision": decision,
            "urgency": urgency,
            "priority": priority,
            "is_advisory_only": True,
            "auto_pit_executed": False,
            "reasons": reasons,
            "suggested_next_action": suggested_next_action,
            "services": services,
            "observed_values": observed_values,
        },
        "fuel_strategy": fuel_strategy,
        "tyre_strategy": tyre_strategy,
        "brake_strategy": brake_strategy,
        "history": history,
    }
