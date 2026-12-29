"""Load and lightly validate a trip YAML fixture."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

REQUIRED_TOP_LEVEL = (
    "trip",
    "parties",
    "vehicle",
    "lodging",
    "fuel_legs",
    "tolls",
    "attractions",
    "days",
)


class TripValidationError(ValueError):
    """Raised when a trip file is missing required structure."""


def load_trip(path: str | Path) -> dict[str, Any]:
    trip_path = Path(path)
    with trip_path.open(encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise TripValidationError(f"{trip_path} must contain a YAML mapping")
    validate_trip(data)
    return data


def validate_trip(data: dict[str, Any]) -> None:
    missing = [key for key in REQUIRED_TOP_LEVEL if key not in data]
    if missing:
        raise TripValidationError(f"Trip file missing keys: {', '.join(missing)}")
    if not data["parties"]:
        raise TripValidationError("Trip must include at least one party")
    if not data["days"]:
        raise TripValidationError("Trip must include at least one day")
    mpg = data["vehicle"].get("mpg")
    kwh = data["vehicle"].get("kwh_per_mile")
    if mpg in (None, 0) and kwh in (None, 0):
        raise TripValidationError("Vehicle needs mpg or kwh_per_mile")
    for day in data["days"]:
        if "stops" not in day or not day["stops"]:
            raise TripValidationError(f"Day {day.get('id', '?')} has no stops")


def party_headcounts(data: dict[str, Any]) -> list[int]:
    counts: list[int] = []
    for party in data["parties"]:
        if "headcount" in party:
            counts.append(int(party["headcount"]))
        else:
            ages = party.get("ages") or []
            counts.append(len(ages) if ages else int(party.get("adults", 0)))
    return counts


def party_size(data: dict[str, Any]) -> int:
    return sum(party_headcounts(data))
