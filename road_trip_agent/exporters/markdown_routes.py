"""Inline chat Markdown: full-day routes, one-tap stops, and price table."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

from road_trip_agent.costs import attraction_totals, summarize_costs
from road_trip_agent.routing import (
    build_multistop_url,
    build_single_stop_url,
    day_route_url,
    stop_pin,
)


def render_routes_markdown(trip: Mapping[str, Any]) -> str:
    meta = trip["trip"]
    avoid = bool(meta.get("avoid_tolls", True))
    extra_pins = trip.get("district_pins") or {}
    costs = summarize_costs(trip)
    attractions = attraction_totals(trip)
    lines: list[str] = []

    title = meta.get("name", "Road trip")
    lines.append(f"# {title}")
    lines.append("")
    lines.append(
        f"{meta.get('dates', '')} · {meta.get('party_summary', '')} · "
        f"Locked base ${costs['budget']['locked_base']:.2f}"
    )
    lines.append("")
    if avoid:
        lines.append(
            "**AVOID TOLLS:** on every highway drive, turn Avoid Tolls ON in "
            "Google Maps / Waze Route Options. Confirm the toggle on iOS before you roll."
        )
        lines.append("")
    lines.append(
        "Pins below are garage / lot entrances. District strips use one default pin. "
        "Single-stop links omit origin so the phone starts from your current location."
    )
    lines.append("")

    lines.append("## Section A: Full-Day Multi-Stop Google Maps Routes")
    lines.append("")
    for day in trip["days"]:
        route = day.get("route") or {}
        url = day_route_url(day, avoid_tolls=avoid)
        chain = route.get("label") or day.get("label")
        lines.append(f"- **{day['label']}** — {chain}")
        lines.append(f"  {url}")
        lines.append("")

    lines.append("## Section B: One-Tap Single-Stop Links")
    lines.append("")
    for day in trip["days"]:
        lines.append(f"### {day['label']}")
        lines.append("")
        for stop in day["stops"]:
            pin = stop_pin(stop, extra_pins)
            url = build_single_stop_url(pin, avoid_tolls=avoid and bool(stop.get("avoid_tolls", True)))
            note = stop.get("note") or stop.get("parking_tip") or ""
            time_label = stop.get("time", "")
            name = stop.get("name", "Stop")
            suffix = f", {note}" if note else ""
            lines.append(f"- {day['short']} {time_label}: [{name}]({url}){suffix}")
        lines.append("")

    lines.append("## Regular vs Portal")
    lines.append("")
    lines.append("| Attraction | Regular (All N) | Portal / Best (All N) | Savings | Book through |")
    lines.append("| --- | ---: | ---: | ---: | --- |")
    for row in attractions["rows"]:
        item = next(a for a in trip["attractions"] if a["id"] == row["id"])
        book = item.get("book_through") or item.get("portal_url") or ""
        lines.append(
            f"| {row['name']} | ${row['regular_all']:.2f} | ${row['portal_all']:.2f} | "
            f"${row['savings']:.2f} | {book} |"
        )
    lines.append(
        f"| **Total** | **${attractions['regular']:.2f}** | "
        f"**${attractions['portal']:.2f}** | **${attractions['savings']:.2f}** | |"
    )
    lines.append("")
    lines.append("## Plain summary")
    lines.append("")
    budget = costs["budget"]
    lines.append(f"- Locked base: ${budget['locked_base']:.2f}")
    lines.append(f"- All-in max ceiling: ${budget['all_in_ceiling']:.2f}")
    lines.append(f"- Fuel: ${budget['fuel']:.2f}")
    lines.append(
        f"- Tolls recommended / ceiling: ${costs['tolls']['recommended_etc']:.2f} / "
        f"${costs['tolls']['fastest_toll_ceiling']:.2f}"
    )
    lines.append(f"- Route: {meta.get('route_summary', '')}")
    lines.append("")
    if trip.get("checklist"):
        lines.append("## Pre-trip checklist")
        lines.append("")
        for item in trip["checklist"]:
            lines.append(f"- [ ] {item['task']} ({item['when']}; {item['who']})")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def write_routes_markdown(trip: Mapping[str, Any], path: str | Path) -> Path:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_routes_markdown(trip), encoding="utf-8")
    return out


def day_overview_url_for_tests(origin: str, destination: str, waypoints: list[str]) -> str:
    return build_multistop_url(origin, destination, waypoints, avoid_tolls=True)
