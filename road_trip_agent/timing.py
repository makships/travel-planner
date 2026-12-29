"""Scheduled-departure drive ranges, leave-by cutoffs, holiday arrival checks, and sunset."""

from __future__ import annotations

import math
from datetime import date, datetime
from typing import Any, Mapping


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


def sunset_local_minutes(
    latitude: float,
    longitude: float,
    year: int,
    month: int,
    day: int,
    utc_offset_hours: float,
) -> int | None:
    """Local sunset as minutes after midnight, using the NOAA sunrise equation.

    Longitude is east-positive (Chicago is negative). ``utc_offset_hours`` is the
    civil offset for that date (CST is -6). Returns ``None`` when the sun does not set.
    """
    n = date(year, month, day).timetuple().tm_yday
    lng_hour = float(longitude) / 15.0
    t = n + ((18.0 - lng_hour) / 24.0)
    mean_anomaly = (0.9856 * t) - 3.289
    true_long = (
        mean_anomaly
        + (1.916 * math.sin(math.radians(mean_anomaly)))
        + (0.020 * math.sin(math.radians(2 * mean_anomaly)))
        + 282.634
    ) % 360.0
    right_asc = math.degrees(math.atan(0.91764 * math.tan(math.radians(true_long)))) % 360.0
    l_quadrant = math.floor(true_long / 90.0) * 90.0
    ra_quadrant = math.floor(right_asc / 90.0) * 90.0
    right_asc = (right_asc + (l_quadrant - ra_quadrant)) / 15.0
    sin_dec = 0.39782 * math.sin(math.radians(true_long))
    cos_dec = math.cos(math.asin(sin_dec))
    cos_h = (
        math.cos(math.radians(90.833)) - (sin_dec * math.sin(math.radians(latitude)))
    ) / (cos_dec * math.cos(math.radians(latitude)))
    if cos_h < -1 or cos_h > 1:
        return None
    # East-positive longitude uses acos for sunset; 360-acos is the west-positive form.
    hour_angle = math.degrees(math.acos(cos_h)) / 15.0
    local_mean = hour_angle + right_asc - (0.06571 * t) - 6.622
    utc_hours = (local_mean - lng_hour) % 24.0
    local_hours = (utc_hours + float(utc_offset_hours)) % 24.0
    minutes = int(round(local_hours * 60.0)) % (24 * 60)
    return minutes


def format_clock(total_minutes: int) -> str:
    return _minutes_to_clock(int(total_minutes))


def parse_iso_date(value: Any) -> date | None:
    text = str(value or "").strip()
    if not text:
        return None
    for fmt in ("%Y-%m-%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(text[:10], fmt).date()
        except ValueError:
            continue
    return None


def resolve_day_sunset_minutes(trip: Mapping[str, Any], day: Mapping[str, Any]) -> int | None:
    """Sunset minutes for a trip day: explicit input wins, else lat/lon + date."""
    explicit = day.get("sunset") or (trip.get("gantt") or {}).get("sunset")
    if explicit:
        try:
            return _clock_to_minutes(str(explicit))
        except (TypeError, ValueError):
            pass
    meta = trip.get("trip") or {}
    lat = day.get("lat", meta.get("lat"))
    lon = day.get("lon", meta.get("lon"))
    offset = day.get("utc_offset_hours", meta.get("utc_offset_hours"))
    parsed = parse_iso_date(day.get("date") or meta.get("start_date"))
    if lat is None or lon is None or offset is None or parsed is None:
        return None
    return sunset_local_minutes(
        float(lat),
        float(lon),
        parsed.year,
        parsed.month,
        parsed.day,
        float(offset),
    )
