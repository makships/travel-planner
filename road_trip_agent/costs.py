"""Deterministic fuel, toll, party-split, savings, and ROI math."""

from __future__ import annotations

from typing import Any, Iterable, Mapping, Sequence

from road_trip_agent.trip import party_headcounts


def money(value: float) -> float:
    return round(float(value) + 1e-12, 2)


def fuel_leg_gallons(miles: float, mpg: float) -> float:
    if mpg <= 0:
        raise ValueError("MPG must be positive")
    return float(miles) / float(mpg)


def fuel_leg_cost(miles: float, mpg: float, price_per_gal: float) -> float:
    return fuel_leg_gallons(miles, mpg) * float(price_per_gal)


def ev_leg_kwh(miles: float, kwh_per_mile: float) -> float:
    return float(miles) * float(kwh_per_mile)


def ev_leg_cost(miles: float, kwh_per_mile: float, price_per_kwh: float) -> float:
    return ev_leg_kwh(miles, kwh_per_mile) * float(price_per_kwh)


def compute_fuel(trip: Mapping[str, Any]) -> dict[str, Any]:
    vehicle = trip["vehicle"]
    mpg = vehicle.get("mpg")
    kwh_per_mile = vehicle.get("kwh_per_mile")
    legs_out: list[dict[str, Any]] = []
    total_miles = 0.0
    total_gallons = 0.0
    total_kwh = 0.0
    unrounded_cost = 0.0

    for leg in trip["fuel_legs"]:
        miles = float(leg["miles"])
        total_miles += miles
        row = {
            "name": leg["name"],
            "state": leg.get("state"),
            "miles": miles,
            "basis": leg.get("basis", ""),
        }
        if mpg:
            price = float(leg["price_per_gal"])
            gallons = fuel_leg_gallons(miles, float(mpg))
            cost = gallons * price
            total_gallons += gallons
            row.update(
                {
                    "mpg": float(mpg),
                    "price_per_gal": price,
                    "gallons": gallons,
                    "cost": cost,
                    "cost_rounded": money(cost),
                }
            )
        else:
            price = float(leg["price_per_kwh"])
            kwh = ev_leg_kwh(miles, float(kwh_per_mile))
            cost = kwh * price
            total_kwh += kwh
            row.update(
                {
                    "kwh_per_mile": float(kwh_per_mile),
                    "price_per_kwh": price,
                    "kwh": kwh,
                    "cost": cost,
                    "cost_rounded": money(cost),
                }
            )
        unrounded_cost += cost
        legs_out.append(row)

    return {
        "legs": legs_out,
        "miles": round(total_miles, 1),
        "gallons": round(total_gallons, 2) if mpg else None,
        "kwh": round(total_kwh, 2) if not mpg else None,
        "cost": money(unrounded_cost),
        "cost_unrounded": unrounded_cost,
    }


def compare_tolls(trip: Mapping[str, Any]) -> dict[str, float]:
    tolls = trip["tolls"]
    recommended = money(tolls["recommended_etc"])
    ceiling = money(tolls["fastest_toll_ceiling"])
    return {
        "recommended_etc": recommended,
        "fastest_toll_ceiling": ceiling,
        "difference": money(ceiling - recommended),
    }


def savings(regular: float | None, portal: float | None) -> float | None:
    if regular is None or portal is None:
        return None
    return money(float(regular) - float(portal))


def attraction_totals(trip: Mapping[str, Any]) -> dict[str, Any]:
    regular = 0.0
    portal = 0.0
    party_portal = [0.0 for _ in trip["parties"]]
    rows = []
    for item in trip["attractions"]:
        if not item.get("paid", True) or item.get("optional"):
            continue
        reg = float(item["regular_all"])
        port = float(item["portal_all"])
        regular += reg
        portal += port
        splits = item.get("portal_party") or []
        for index, value in enumerate(splits):
            party_portal[index] += float(value)
        rows.append(
            {
                "id": item["id"],
                "name": item["name"],
                "regular_all": money(reg),
                "portal_all": money(port),
                "savings": savings(reg, port),
                "portal_party": [money(v) for v in splits],
            }
        )
    return {
        "rows": rows,
        "regular": money(regular),
        "portal": money(portal),
        "savings": money(regular - portal),
        "portal_party": [money(v) for v in party_portal],
    }


def split_equal(total: float, n: int) -> list[float]:
    if n <= 0:
        raise ValueError("Need at least one party")
    share = money(total / n)
    parts = [share] * n
    drift = money(total - sum(parts))
    parts[0] = money(parts[0] + drift)
    return parts


def split_by_headcount(total: float, headcounts: Sequence[int]) -> list[float]:
    people = sum(headcounts)
    if people <= 0:
        raise ValueError("Headcount must be positive")
    parts = [money(total * count / people) for count in headcounts]
    drift = money(total - sum(parts))
    parts[-1] = money(parts[-1] + drift)
    return parts


def parking_total(trip: Mapping[str, Any]) -> float:
    return money(sum(float(item["cost"]) for item in trip.get("parking", [])))


def lodging_total(trip: Mapping[str, Any]) -> float:
    lodging = trip["lodging"]
    if "total" in lodging:
        return money(lodging["total"])
    return money(float(lodging["cost_per_room"]) * int(lodging.get("rooms", 1)))


def food_total(trip: Mapping[str, Any]) -> float:
    return money(trip.get("food", {}).get("total", 0.0))


def allocate_parties(trip: Mapping[str, Any]) -> dict[str, Any]:
    heads = party_headcounts(trip)
    n = len(heads)
    fuel = compute_fuel(trip)["cost"]
    tolls = compare_tolls(trip)["recommended_etc"]
    lodging = lodging_total(trip)
    parking = parking_total(trip)
    food = food_total(trip)
    tickets = attraction_totals(trip)

    lodging_parts = trip["lodging"].get("party_split") or split_equal(lodging, n)
    parking_parts = split_equal(parking, n)
    fuel_parts = split_equal(fuel, n)
    toll_parts = split_equal(tolls, n)
    food_parts = split_by_headcount(food, heads)
    ticket_parts = tickets["portal_party"]
    if len(ticket_parts) != n:
        ticket_parts = split_equal(tickets["portal"], n)

    party_locked = []
    for index in range(n):
        party_locked.append(
            money(
                float(lodging_parts[index])
                + float(ticket_parts[index])
                + float(parking_parts[index])
                + float(fuel_parts[index])
                + float(toll_parts[index])
                + float(food_parts[index])
            )
        )

    locked_base = money(lodging + tickets["portal"] + parking + fuel + tolls + food)
    ceiling_adds = trip.get("ceiling_adds") or []
    ceiling_total_adds = money(sum(float(item["all"]) for item in ceiling_adds))
    ceiling = money(locked_base + ceiling_total_adds)
    ceiling_party = [0.0] * n
    for item in ceiling_adds:
        splits = item.get("party") or split_equal(float(item["all"]), n)
        for index in range(n):
            ceiling_party[index] += float(splits[index])
    ceiling_party = [money(party_locked[i] + ceiling_party[i]) for i in range(n)]

    return {
        "headcounts": heads,
        "lodging": lodging,
        "attractions_portal": tickets["portal"],
        "attractions_regular": tickets["regular"],
        "attractions_savings": tickets["savings"],
        "parking": parking,
        "fuel": fuel,
        "tolls": tolls,
        "food": food,
        "locked_base": locked_base,
        "party_locked": party_locked,
        "ceiling_adds": ceiling_total_adds,
        "all_in_ceiling": ceiling,
        "party_ceiling": ceiling_party,
        "splits": {
            "lodging": [money(v) for v in lodging_parts],
            "tickets": [money(v) for v in ticket_parts],
            "parking": parking_parts,
            "fuel": fuel_parts,
            "tolls": toll_parts,
            "food": food_parts,
        },
    }


def attraction_roi(trip: Mapping[str, Any]) -> dict[str, Any]:
    rows = []
    ticket_sum = 0.0
    parking_sum = 0.0
    hours_sum = 0.0
    for item in trip["attractions"]:
        if not item.get("paid", True) or item.get("optional"):
            continue
        hours = float(item["planned_hours"])
        if hours <= 0:
            raise ValueError(f"planned_hours must be positive for {item['id']}")
        ticket = float(item["portal_all"])
        parking = float(item.get("parking_allocated", 0.0))
        total = ticket + parking
        rows.append(
            {
                "id": item["id"],
                "name": item["name"],
                "ticket": money(ticket),
                "parking": money(parking),
                "total": money(total),
                "hours": hours,
                "roi_ticket": money(ticket / hours),
                "roi_with_parking": money(total / hours),
            }
        )
        ticket_sum += ticket
        parking_sum += parking
        hours_sum += hours
    return {
        "rows": rows,
        "ticket_sum": money(ticket_sum),
        "parking_sum": money(parking_sum),
        "hours_sum": hours_sum,
        "avg_ticket_roi": money(ticket_sum / hours_sum) if hours_sum else None,
        "avg_with_parking_roi": money((ticket_sum + parking_sum) / hours_sum)
        if hours_sum
        else None,
    }


def summarize_costs(trip: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "fuel": compute_fuel(trip),
        "tolls": compare_tolls(trip),
        "attractions": attraction_totals(trip),
        "budget": allocate_parties(trip),
        "roi": attraction_roi(trip),
    }


def paid_attractions(trip: Mapping[str, Any]) -> Iterable[Mapping[str, Any]]:
    for item in trip["attractions"]:
        if item.get("paid", True) and not item.get("optional"):
            yield item
