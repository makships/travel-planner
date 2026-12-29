from pathlib import Path

from road_trip_agent.maps import city_cluster, day_map_stops, render_route_map
from road_trip_agent.routing import (
    audit_address,
    audit_trip_addresses,
    geocode_city_zip_mismatch,
)
from road_trip_agent.timing import (
    estimate_drive_range,
    format_clock,
    holiday_arrival_ok,
    leave_by_cutoff,
    resolve_day_sunset_minutes,
    sunset_local_minutes,
)
from road_trip_agent.trip import load_trip

FIXTURE = Path(__file__).resolve().parents[1] / "examples" / "chicago-dec-2026.yaml"


def test_address_audit_flags_missing_zip_and_directional():
    issues = audit_address("8601 Menard Ave")
    assert "missing ZIP" in issues
    assert "missing city or state" in issues
    assert "likely missing directional prefix" in issues

    missing_prefix = audit_address("8601 Menard Ave, Morton Grove, IL 60053")
    assert missing_prefix == ["likely missing directional prefix"]

    assert audit_address("8601 N Menard Ave, Morton Grove, IL 60053") == []
    assert audit_address("Columbus, OH") == []
    assert audit_address("9344 Ballard Rd, Des Plaines, IL 60016") == []


def test_geocode_city_zip_mismatch_flags_wrong_suburb():
    mismatch = geocode_city_zip_mismatch(
        "8601 N Menard Ave, Morton Grove, IL 60053",
        {"city": "Oak Lawn", "zip": "60459"},
    )
    assert mismatch is not None
    assert "60459" in mismatch
    assert "oak lawn" in mismatch
    issues = audit_address(
        "8601 N Menard Ave, Morton Grove, IL 60053",
        geocode={"city": "Oak Lawn", "postcode": "60459"},
    )
    assert any(item.startswith("geocode mismatch") for item in issues)


def test_chicago_fixture_passes_address_audit():
    trip = load_trip(FIXTURE)
    assert audit_trip_addresses(trip) == []
    pins = []
    for day in trip["days"]:
        for stop in day["stops"]:
            pin = stop.get("pin") or stop.get("address") or ""
            if "Menard" in pin:
                pins.append(pin)
    assert pins
    assert all(pin == "8601 N Menard Ave, Morton Grove, IL 60053" for pin in pins)


def test_scheduled_drive_range_and_leave_by_cutoff():
    buffered = estimate_drive_range(24, 16, weekend=False)
    assert buffered["source"] == "free-flow OSRM plus buffer"
    assert buffered["high_min"] > buffered["low_min"]
    assert "typically" in buffered["label"]
    assert "OSRM" in buffered["display"]

    aware = estimate_drive_range(
        24,
        16,
        traffic_aware_low=22,
        traffic_aware_high=50,
    )
    assert aware["source"] == "traffic-aware source"
    assert aware["label"] == "typically 22-50 min"

    leave = leave_by_cutoff("5:30 PM", 50)
    assert leave["leave_by"] == "4:40 PM"
    assert "50+" in leave["rule"]


def test_holiday_last_entry_and_grace():
    assert holiday_arrival_ok("6:10 PM", "6:00 PM", 15) is True
    assert holiday_arrival_ok("6:20 PM", "6:00 PM", 15) is False


def test_sunset_calculation_needs_no_network():
    minutes = sunset_local_minutes(41.8781, -87.6298, 2026, 12, 24, -6)
    assert minutes is not None
    assert 16 * 60 <= minutes <= 16 * 60 + 40
    assert format_clock(minutes).endswith("PM")
    trip = load_trip(FIXTURE)
    thu = resolve_day_sunset_minutes(trip, trip["days"][0])
    assert thu == minutes
    override = resolve_day_sunset_minutes(trip, {**trip["days"][0], "sunset": "4:30 PM"})
    assert override == 16 * 60 + 30


def test_route_map_png_and_highway_callout(tmp_path):
    trip = load_trip(FIXTURE)
    thu = trip["days"][0]
    stops = day_map_stops(thu, trip.get("district_pins"))
    assert stops
    fri_stops = day_map_stops(trip["days"][1], trip.get("district_pins"))
    assert any(stop["optional"] for stop in fri_stops)
    plotted, callout = city_cluster(stops)
    assert callout and "Highway leg cropped" in callout
    assert len(plotted) < len(stops)
    path = render_route_map(thu, tmp_path / "thu.png", extra_pins=trip.get("district_pins"))
    assert path.exists()
    assert path.stat().st_size > 1000
