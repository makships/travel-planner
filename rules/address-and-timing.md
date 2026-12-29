# Address, drive-time, holiday-hour, and optional-slot rules

These checks run before any workbook, Markdown route, or KML is treated as finished. A pretty itinerary with a wrong pin or an off-peak ETA is not a finished packet.

## Address collision and directional-prefix audit

Every **street** address must include:

1. The directional prefix (`N` / `S` / `E` / `W`, or a diagonal) **when the street uses one**
2. City
3. State
4. 5-digit ZIP

Use that full string in **display labels** and in **Google Maps URLs**. A missing prefix or ZIP can autocomplete to a different city.

Generalized lesson: `8601 Menard Ave` without `N` and without a ZIP can resolve to a same-named street in another suburb, sending the driver on a long wrong loop. The verified pin is `8601 N Menard Ave, Morton Grove, IL 60053`.

City-only highway endpoints such as `Columbus, OH` are allowed. District default pins still follow the full-address rule.

### Pre-output checklist

Before delivery, confirm all of the following:

- Every street address includes the directional prefix where the street uses one.
- Every street address includes city, state, and a 5-digit ZIP.
- Display labels and Google Maps URLs use the same verified address.
- If a geocoder is available, the returned city and ZIP match the intended pin.

The Python helper `audit_address` / `audit_trip_addresses` flags:

- a missing ZIP
- a missing city or state
- a likely missing directional on a known directional street
- optionally, a geocoded city or ZIP that does not match the written address

Do not ship a packet that fails this audit. Fix the pin, then rebuild Maps URLs.

## Scheduled departure-time drive ranges

Estimate every drive for the **actual scheduled departure date and time**, including rush hour and holiday traffic. Never quote an off-peak duration from the moment you happened to search.

Show a **range**, not a single optimistic minute count.

Label the source honestly:

- `traffic-aware source` — a live or historical traffic model for that departure
- `free-flow OSRM plus buffer` — free-flow routing plus a rush-hour / holiday buffer. Do not call this traffic-aware.

Before any timed-entry slot, publish a **leave-by cutoff** from the **upper bound** of the inbound range. Example: a leg showing `typically 22-50 min` before a 5:30 PM slot means leave at least 50 minutes before the slot (leave by 4:40 PM), plus any unload or security buffer the venue requires.

If the only available engine is free-flow OSRM, say so and still apply the buffer. Do not present free-flow minutes as the holiday rush-hour ETA.

## Holiday hours, last entry, and grace period

Check three clocks separately from regular weekly hours:

1. **Date-specific holiday hours** (open / close that calendar day)
2. **Last-entry cutoff** (often earlier than posted close)
3. **Late-arrival grace period**, if the venue publishes one

Example pattern: a venue open 12:00–10:00 PM on normal Fridays may run 10:00 AM–8:00 PM on a holiday, with last entry at 6:00 PM and a 15-minute grace. A 6:10 PM arrival can still be inside grace; a 6:20 PM arrival is late. Regular Friday hours do not answer the holiday question.

Put the holiday open, close, last entry, and grace in the stop note, the Gantt hover note, and the call checklist. If last entry cannot be met after the leave-by cutoff, move or drop the stop.

## Optional itinerary rows

An OPTIONAL stop is a clearly labeled extra, not part of the locked day.

- Tint OPTIONAL rows on `Drive & GPS Stops` and on the Gantt.
- Mention OPTIONAL evening stops in the Gantt evening note.
- Draw dashed OPT pins on `Route Maps`.
- Exclude OPTIONAL paid rows from locked budget totals, ROI, Booking paid totals, and the Regular vs Portal locked table.

Ceiling adds stay on the budget ceiling. OPTIONAL itinerary rows stay out of the locked base. A packet that silently folds an optional ticket into the locked total is wrong.
