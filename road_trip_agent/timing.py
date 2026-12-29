"""Scheduled-departure drive ranges, leave-by cutoffs, and holiday arrival checks."""

from __future__ import annotations

from typing import Any


def _clock_to_minutes(value: str) -> int:
    text = str(value).strip().upper().replace(".", "")
    if "AM" in text or "PM" in text:
        clock, meridiem = text.replace("AM", " AM").replace("PM", " PM").split()
        hour_s, minute_s = clock.split(":") if ":" in clock else (clock, "00")
        hour = int(hour_s) % 12
        if meridiem == "PM":
            hour += 12
        return hour * 60 + int(minute_s)
    hour_s, minute_s = text.split(":")
    return int(hour_s) * 60 + int(minute_s)


def _minutes_to_clock(total: int) -> str:
    total = max(0, total)
    hour, minute = divmod(total, 60)
    suffix = "AM" if hour < 12 else "PM"
    display = hour % 12 or 12
    return f"{display}:{minute:02d} {suffix}"


def estimate_drive_range(
    free_flow_minutes: float,
    departure_hour: int,
    *,
    holiday: bool = False,
    weekend: bool = False,
    traffic_aware_low: float | None = None,
    traffic_aware_high: float | None = None,
) -> dict[str, Any]:
    """Estimate a drive-time range for the scheduled departure, not query time.

    Traffic-aware bounds win when both are supplied. Otherwise the range is
    free-flow OSRM plus a rush-hour / holiday buffer, and the source label says so.
    """
    if free_flow_minutes < 0:
        raise ValueError("free_flow_minutes must be non-negative")
    if traffic_aware_low is not None and traffic_aware_high is not None:
        low = float(traffic_aware_low)
        high = float(traffic_aware_high)
        source = "traffic-aware source"
    else:
        rush = (not weekend) and (7 <= int(departure_hour) <= 9 or 15 <= int(departure_hour) <= 18)
        if rush:
            low_factor, high_factor = 1.25, 2.10
        elif holiday:
            low_factor, high_factor = 1.15, 1.70
        else:
            low_factor, high_factor = 1.10, 1.35
        if holiday and rush:
            high_factor = 2.30
        low = float(free_flow_minutes) * low_factor
        high = float(free_flow_minutes) * high_factor
        source = "free-flow OSRM plus buffer"
    low_i = max(1, round(low))
    high_i = max(low_i, round(high))
    label = f"typically {low_i}-{high_i} min"
    return {
        "low_min": low_i,
        "high_min": high_i,
        "label": label,
        "source": source,
        "display": f"{label} ({source})",
        "departure_hour": int(departure_hour),
        "holiday": bool(holiday),
    }


def leave_by_cutoff(slot_time: str, upper_bound_min: float, unload_min: int = 0) -> dict[str, Any]:
    """Leave early enough to cover the upper bound of the drive range.

    A leg of typically 22-50 min before a timed slot means leave at least
    50 minutes before that slot, plus any unload buffer.
    """
    slot = _clock_to_minutes(slot_time)
    lead = int(round(float(upper_bound_min))) + int(unload_min)
    leave = slot - lead
    return {
        "slot": slot_time,
        "upper_bound_min": int(round(float(upper_bound_min))),
        "unload_min": int(unload_min),
        "leave_by": _minutes_to_clock(leave),
        "leave_by_minutes": leave,
        "rule": f"leave {int(round(float(upper_bound_min)))}+ min before the slot",
    }


def holiday_arrival_ok(
    arrival_time: str,
    last_entry_time: str,
    grace_min: int = 0,
) -> bool:
    """True when arrival is within last entry plus the published grace period."""
    arrival = _clock_to_minutes(arrival_time)
    last_entry = _clock_to_minutes(last_entry_time)
    return arrival <= last_entry + int(grace_min)


def departure_hour_from_label(time_label: str) -> int:
    token = str(time_label).replace("–", "-").replace("—", "-").split("-")[0].strip()
    if not token:
        return 12
    return _clock_to_minutes(token) // 60
