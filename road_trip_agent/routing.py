"""Google Maps URL builders, address audit, and an optional OSRM driving helper."""

from __future__ import annotations

import re
from typing import Any, Iterable, Mapping, Sequence
from urllib.parse import quote

import httpx

MAPS_DIR = "https://www.google.com/maps/dir/?api=1"
DEFAULT_OSRM = "https://router.project-osrm.org"

# District default pins: route to one agreed garage/lot pin for the strip.
DEFAULT_DISTRICT_PINS: dict[str, str] = {
    "devon": "2309 W Devon Ave, Chicago, IL 60659",
    "devon ave": "2309 W Devon Ave, Chicago, IL 60659",
    "devon avenue": "2309 W Devon Ave, Chicago, IL 60659",
}


def encode_maps_value(value: str) -> str:
    """Percent-encode a Maps URL value. Commas become %2C; pipes become %7C."""
    return quote(str(value).strip(), safe="")


def resolve_district_pin(
    place: str | None = None,
    district: str | None = None,
    fallback: str | None = None,
    extra_pins: Mapping[str, str] | None = None,
) -> str:
    """Return the default pin for a district, else the explicit place or fallback."""
    pins = dict(DEFAULT_DISTRICT_PINS)
    if extra_pins:
        pins.update({key.lower(): value for key, value in extra_pins.items()})
    if district:
        key = district.strip().lower()
        if key in pins:
            return pins[key]
    if place:
        key = place.strip().lower()
        if key in pins:
            return pins[key]
        return place
    if fallback:
        return fallback
    raise ValueError("resolve_district_pin needs a place, district, or fallback")


def build_single_stop_url(destination: str, avoid_tolls: bool = True) -> str:
    """One-tap directions to a pin. Origin is omitted so the phone uses current GPS."""
    if not destination or not str(destination).strip():
        raise ValueError("destination is required")
    url = (
        f"{MAPS_DIR}&destination={encode_maps_value(destination)}"
        "&travelmode=driving"
    )
    if avoid_tolls:
        url += "&avoid=tolls"
    if "origin=" in url:
        raise RuntimeError("single-stop URLs must omit origin")
    return url


def build_multistop_url(
    origin: str,
    destination: str,
    waypoints: Sequence[str] | None = None,
    avoid_tolls: bool = True,
) -> str:
    """Full-day overview route with optional waypoints joined by %7C."""
    if not origin or not destination:
        raise ValueError("origin and destination are required")
    url = (
        f"{MAPS_DIR}&origin={encode_maps_value(origin)}"
        f"&destination={encode_maps_value(destination)}"
        "&travelmode=driving"
    )
    cleaned = [item for item in (waypoints or []) if item and str(item).strip()]
    if cleaned:
        encoded = "%7C".join(encode_maps_value(item) for item in cleaned)
        url += f"&waypoints={encoded}"
    if avoid_tolls:
        url += "&avoid=tolls"
    return url


def day_route_url(day: Mapping[str, Any], avoid_tolls: bool = True) -> str:
    route = day.get("route") or {}
    origin = route.get("origin") or day.get("origin")
    destination = route.get("destination") or day.get("destination")
    waypoints = route.get("waypoints") or []
    return build_multistop_url(origin, destination, waypoints, avoid_tolls=avoid_tolls)


def stop_pin(stop: Mapping[str, Any], extra_pins: Mapping[str, str] | None = None) -> str:
    if stop.get("pin"):
        return str(stop["pin"])
    district = stop.get("district")
    address = stop.get("address") or stop.get("parking_address")
    if district:
        return resolve_district_pin(place=address, district=str(district), extra_pins=extra_pins)
    if address:
        return str(address)
    raise ValueError(f"Stop {stop.get('name', '?')} has no pin or address")


class OsrmClient:
    """Thin OSRM wrapper with a mockable HTTP client and offline fallback."""

    def __init__(
        self,
        base_url: str = DEFAULT_OSRM,
        client: httpx.Client | None = None,
        timeout: float = 8.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self._client = client
        self.timeout = timeout

    def driving_route(
        self,
        origin_lon_lat: tuple[float, float],
        dest_lon_lat: tuple[float, float],
        fallback_miles: float | None = None,
        fallback_minutes: float | None = None,
    ) -> dict[str, Any]:
        lon1, lat1 = origin_lon_lat
        lon2, lat2 = dest_lon_lat
        url = (
            f"{self.base_url}/route/v1/driving/"
            f"{lon1},{lat1};{lon2},{lat2}"
            "?overview=false"
        )
        try:
            payload = self._get_json(url)
            route = payload["routes"][0]
            meters = float(route["distance"])
            seconds = float(route["duration"])
            return {
                "ok": True,
                "source": "osrm",
                "miles": meters / 1609.344,
                "minutes": seconds / 60.0,
            }
        except Exception as exc:  # noqa: BLE001 — offline fallback is intentional
            if fallback_miles is None and fallback_minutes is None:
                return {
                    "ok": False,
                    "source": "offline",
                    "error": str(exc),
                    "miles": None,
                    "minutes": None,
                }
            return {
                "ok": False,
                "source": "fallback",
                "error": str(exc),
                "miles": fallback_miles,
                "minutes": fallback_minutes,
            }

    def _get_json(self, url: str) -> dict[str, Any]:
        if self._client is not None:
            response = self._client.get(url, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        with httpx.Client(timeout=self.timeout) as client:
            response = client.get(url)
            response.raise_for_status()
            return response.json()


ZIP_RE = re.compile(r"\b\d{5}(?:-\d{4})?\b")
STATE_RE = re.compile(r"\b[A-Z]{2}\b")
STREET_RE = re.compile(r"^\s*\d+\s+")
DIRECTIONAL_RE = re.compile(
    r"^\s*\d+\s+(?:N|S|E|W|NE|NW|SE|SW)\b",
    re.IGNORECASE,
)

# Streets whose local grid uses a directional prefix. A missing prefix can
# geocode to a different city (Menard Ave without N → Oak Lawn, not Morton Grove).
KNOWN_DIRECTIONAL_STREETS: dict[tuple[str, str], str] = {
    ("menard ave", "morton grove"): "N",
    ("menard avenue", "morton grove"): "N",
    ("michigan ave", "chicago"): "N",
    ("michigan avenue", "chicago"): "N",
    ("devon ave", "chicago"): "W",
    ("devon avenue", "chicago"): "W",
    ("belden ave", "chicago"): "W",
    ("chicago ave", "chicago"): "E",
    ("central park ave", "chicago"): "N",
    ("pulaski rd", "chicago"): "N",
    ("pulaski road", "chicago"): "N",
    ("randolph st", "chicago"): "E",
    ("grand ave", "chicago"): "E",
    ("higgins rd", "rosemont"): "W",
    ("higgins road", "rosemont"): "W",
}


def is_street_address(address: str | None) -> bool:
    return bool(address and STREET_RE.search(str(address)))


def _city_from_address(address: str) -> str:
    parts = [part.strip() for part in str(address).split(",")]
    if len(parts) >= 2:
        return parts[1]
    return ""


def likely_missing_directional(address: str) -> bool:
    """True when a known directional street is written without N/S/E/W."""
    text = str(address or "").strip()
    if not is_street_address(text) or DIRECTIONAL_RE.search(text):
        return False
    lower = text.lower()
    city = _city_from_address(text).lower()
    for (street, known_city), _prefix in KNOWN_DIRECTIONAL_STREETS.items():
        if street in lower and (not city or known_city in city or known_city in lower):
            return True
    return False


def audit_address(
    address: str | None,
    *,
    geocode: Mapping[str, Any] | None = None,
) -> list[str]:
    """Flag a street address that is missing ZIP, city/state, or a likely directional.

    City-only pins such as ``Columbus, OH`` are allowed. Optional ``geocode`` may
    include ``city`` and ``zip`` / ``postcode`` from a geocoder; a mismatch is flagged.
    """
    text = str(address or "").strip()
    issues: list[str] = []
    if not text:
        return ["missing address"]
    if not is_street_address(text):
        return issues
    if not ZIP_RE.search(text):
        issues.append("missing ZIP")
    if "," not in text or not STATE_RE.search(text):
        issues.append("missing city or state")
    if likely_missing_directional(text):
        issues.append("likely missing directional prefix")
    if geocode:
        mismatch = geocode_city_zip_mismatch(text, geocode)
        if mismatch:
            issues.append(mismatch)
    return issues


def geocode_city_zip_mismatch(address: str, geocode: Mapping[str, Any]) -> str | None:
    """Return a mismatch note when a geocoder lands in a different city or ZIP."""
    expected_zip_match = ZIP_RE.search(address or "")
    expected_zip = expected_zip_match.group(0)[:5] if expected_zip_match else ""
    expected_city = _city_from_address(address).lower()
    got_zip = str(geocode.get("zip") or geocode.get("postcode") or "").strip()[:5]
    got_city = str(geocode.get("city") or geocode.get("town") or "").strip().lower()
    problems = []
    if expected_zip and got_zip and expected_zip != got_zip:
        problems.append(f"ZIP {got_zip} != {expected_zip}")
    if expected_city and got_city and expected_city != got_city:
        problems.append(f"city {got_city} != {expected_city}")
    if not problems:
        return None
    return "geocode mismatch: " + "; ".join(problems)


def collect_trip_addresses(trip: Mapping[str, Any]) -> list[tuple[str, str]]:
    """Return (label, address) pairs that must be safe to paste into Maps."""
    found: list[tuple[str, str]] = []
    lodging = trip.get("lodging") or {}
    if lodging.get("address"):
        found.append(("lodging", str(lodging["address"])))
    for day in trip.get("days") or []:
        route = day.get("route") or {}
        for key in ("origin", "destination"):
            if route.get(key):
                found.append((f"{day.get('id', '?')} route {key}", str(route[key])))
        for waypoint in route.get("waypoints") or []:
            found.append((f"{day.get('id', '?')} waypoint", str(waypoint)))
        for stop in day.get("stops") or []:
            pin = stop.get("pin") or stop.get("address")
            if pin:
                found.append((f"{day.get('id', '?')} {stop.get('name', 'stop')}", str(pin)))
            if stop.get("address") and stop.get("address") != pin:
                found.append(
                    (f"{day.get('id', '?')} {stop.get('name', 'stop')} address", str(stop["address"]))
                )
    return found


def audit_trip_addresses(trip: Mapping[str, Any]) -> list[dict[str, Any]]:
    findings = []
    for label, address in collect_trip_addresses(trip):
        issues = audit_address(address)
        if issues:
            findings.append({"label": label, "address": address, "issues": issues})
    return findings


PRE_OUTPUT_ADDRESS_CHECKLIST = (
    "Every street address includes the directional prefix (N/S/E/W) where the street uses one.",
    "Every street address includes city, state, and a 5-digit ZIP.",
    "Display labels and Google Maps URLs use the same verified address.",
    "If a geocoder is available, the returned city and ZIP match the intended pin.",
)


def highway_leg(stop: Mapping[str, Any]) -> bool:
    kind = str(stop.get("kind", "")).lower()
    return kind in {"drive", "highway", "depart", "return"} or bool(stop.get("highway"))


def iter_drive_stops(days: Iterable[Mapping[str, Any]]) -> Iterable[Mapping[str, Any]]:
    for day in days:
        for stop in day.get("stops", []):
            yield stop
