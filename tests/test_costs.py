from pathlib import Path

from road_trip_agent.costs import (
    attraction_roi,
    attraction_totals,
    compare_tolls,
    compute_fuel,
    savings,
    summarize_costs,
)
from road_trip_agent.trip import load_trip

FIXTURE = Path(__file__).resolve().parents[1] / "examples" / "chicago-dec-2026.yaml"


def test_chicago_fuel_tolls_tickets_and_locked_base():
    trip = load_trip(FIXTURE)
    summary = summarize_costs(trip)

    assert summary["fuel"]["miles"] == 873.3
    assert summary["fuel"]["gallons"] == 51.37
    assert summary["fuel"]["cost"] == 170.49

    tolls = compare_tolls(trip)
    assert tolls["recommended_etc"] == 5.00
    assert tolls["fastest_toll_ceiling"] == 53.54
    assert tolls["difference"] == 48.54

    tickets = attraction_totals(trip)
    assert tickets["regular"] == 944.19
    assert tickets["portal"] == 724.09
    assert tickets["savings"] == 220.10
    assert tickets["portal_party"] == [308.62, 415.47]

    budget = summary["budget"]
    assert budget["locked_base"] == 1921.54
    assert budget["all_in_ceiling"] == 2099.19
    assert budget["food"] == 541.00
    assert budget["parking"] == 85.00
    assert budget["lodging"] == 395.96


def test_savings_and_roi_helpers():
    assert savings(265.00, 215.00) == 50.00
    assert savings(None, 10) is None
    trip = load_trip(FIXTURE)
    roi = attraction_roi(trip)
    assert roi["hours_sum"] == 8.25
    assert roi["ticket_sum"] == 724.09
    assert roi["avg_ticket_roi"] == 87.77
    balloon = next(row for row in roi["rows"] if row["id"] == "balloon")
    assert balloon["roi_with_parking"] == 77.72


def test_optional_rows_do_not_change_locked_totals():
    trip = load_trip(FIXTURE)
    baseline = summarize_costs(trip)
    assert any(item.get("optional") for item in trip["attractions"])
    assert baseline["budget"]["locked_base"] == 1921.54
    assert baseline["attractions"]["portal"] == 724.09
    trip["attractions"].append(
        {
            "id": "optional_extra",
            "name": "OPTIONAL extra ticket",
            "paid": True,
            "optional": True,
            "regular_all": 99.00,
            "portal_all": 80.00,
            "portal_party": [32.00, 48.00],
            "planned_hours": 1.0,
            "parking_allocated": 0.0,
        }
    )
    after = summarize_costs(trip)
    assert after["budget"]["locked_base"] == baseline["budget"]["locked_base"]
    assert after["attractions"]["portal"] == baseline["attractions"]["portal"]
    assert after["attractions"]["regular"] == baseline["attractions"]["regular"]
    assert after["roi"]["ticket_sum"] == baseline["roi"]["ticket_sum"]


def test_fuel_recomputes_when_mpg_changes():
    trip = load_trip(FIXTURE)
    base = compute_fuel(trip)["cost"]
    trip["vehicle"]["mpg"] = 34.0
    cheaper = compute_fuel(trip)["cost"]
    assert cheaper < base
    assert cheaper == round(base / 2, 2) or abs(cheaper - base / 2) < 0.02
