# Pricing, fuel, tolls, and ROI

All money figures in the deliverables must be traceable to a party split, a published price, or a formula. Do not hardcode a grand total that the line items cannot reproduce.

## Age-bracket traps

Never price "5 people" as 5 adults or as 2 adults + 3 generic kids.

- Record every traveler's exact age.
- Read each attraction's own brackets. Common traps:
  - `Adult 12+` (a 12-year-old pays the adult rate)
  - `Adult 14+` or `Adult 18+`
  - Youth `7–17` or reduced `12–17` (a 12-year-old is **not** an adult here)
  - Child `3–11` (an 8-year-old is a child; a 12-year-old may not be)
- Recompute the party total per attraction. The same 12-year-old can be an adult at one gate and a youth at the next.
- Show Party 1 and Party 2 ticket totals, not only the all-party total.

## Regular vs Portal vs Savings

For every paid attraction:

| Field | Meaning |
| --- | --- |
| Regular Price (All N) | Official gate / door / walk-up price for the whole party |
| Portal / Best Price (All N) | Lowest legitimate prepaid price you will actually book (official advance, Bucket Listers, Tripster, Groupon, AAA, membership) |
| Savings ($) | `Regular − Portal` when both are numbers |

Rules:

- Prefer the official advance price when a third-party portal is only a few dollars cheaper but adds redemption risk. Note the cheaper portal as an alternative; lock the price you will actually use.
- If portal price equals regular price, savings is `0`, not blank.
- Free stops use `0` or `Food` / `Lodging` labels consistently. Savings stays blank for non-numeric rows.
- Peak vs off-peak: holiday and weekend gates often jump. If the locked day is a peak day, price the peak calendar, not the "from" teaser.
- Dynamic pricing warning: "from" prices are not quotes. Re-check the cart for the locked date and time before telling the user to buy.
- Advance-purchase deadlines are checklist items (example: online price requires purchase ≥ 48 hours before entry).

Savings formula for the Booking Quick List:

```
=IF(AND(ISNUMBER(D),ISNUMBER(E)),D-E,"")
```

## Party-split allocator

Default split unless the user overrides it:

- **Lodging, parking, fuel, tolls**: 50/50 across the two parties (shared vehicle and rooms).
- **Food**: weighted by headcount (2/5 vs 3/5 for a 2-adult party and a 3-person party).
- **Tickets**: exact age-bracket cost of the people in that party.

Locked base =

```
lodging + locked attraction portal totals + base parking + fuel + recommended tolls + food estimate
```

All-in max ceiling = locked base + named ceiling adds (door-price upgrades, optional rides, peak-day ticket deltas, short-park fees, fastest-toll ceiling minus recommended tolls).

## Fuel

State-by-state, never one blended guess.

```
gallons = miles / MPG
fuel_cost = gallons × state_$_per_gallon
```

- MPG (or EV efficiency) lives in a yellow input cell.
- Split every long leg at state lines.
- Price each state with that state's $/gal (or local charging $/kWh).
- Add in-city loops as their own legs.
- EV: `kWh = miles × kWh_per_mile`, then `cost = kWh × $/kWh`. Keep the same state-by-state structure.
- Sum unrounded leg costs, then round the trip total to cents. Display legs at two decimals.
- AAA or membership fuel discounts: note them as optional savings. Do not silently subtract them from the locked base unless the user confirmed the membership and the station.

## Tolls

Always compare two routes:

1. **Recommended ETC route** (`recommended_etc`) — usually the route with `avoid=tolls` plus the unavoidable plaza cost if a short tolled segment remains.
2. **Fastest toll ceiling** (`fastest_toll_ceiling`) — the GPS default that may take the expensive toll road and bridge.

Locked base uses the recommended route. The difference belongs in the ceiling, labeled as unused unless the driver ignores Avoid Tolls.

- E-ZPass / I-PASS vs Pay By Plate / cash: cash and plate billing are often about 2×. If the vehicle has a transponder, price the transponder rate and say so.
- Round-trip both directions.
- Put a bold **AVOID TOLLS** banner on the Drive & GPS Stops tab when that is the plan.

## Attraction + parking ROI

```
ROI_$/hr = (attraction_cost + allocated_parking) / planned_hours
```

- `attraction_cost` is the locked portal / best price for the whole party.
- Allocate park-once parking to the paid attractions that share that park, split by planned hours.
- Free stops can appear in the itinerary; they do not need an ROI row unless parking is material.
- Report both ticket-only $/hr and ticket+parking $/hr for the paid set.
- ROI is a comparison aid, not a reason to drop a locked must-do.

## Membership tips

List only perks that change a buy or a fill-up:

- AAA fuel discounts at named stations, and AAA ticket windows
- Warehouse or card-linked dining
- Museum reciprocal admission

Do not invent a discount. If unverified, put it on the checklist as "confirm", not in the locked math.
