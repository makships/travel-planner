# Output formats

Every finished trip produces the deliverables below. ChatGPT / Claude / Grok / Cursor users paste these specs with `AGENT.md`. The Python CLI writes the same shapes from a trip YAML file.

Do not invent extra tabs as the primary deliverable. Archive or hide draft tabs. The canonical workbook has exactly these five visible tabs, in this order:

1. `Final Budget & Checklist`
2. `Itinerary Gantt`
3. `Booking Quick List`
4. `Drive & GPS Stops`
5. `Route Maps`

Any `[Archive]` tabs stay hidden and sit after `Route Maps`.

Print layout: landscape, fit to width, repeating header rows, frozen title rows. Currency `$0.00`. One decimal or two as noted. **Zero formula-error strings.**

Color palette:

| Role | Hex |
| --- | --- |
| Title / navy bar | `#1B365D` |
| Section bar | `#2E75B6` |
| Editable input | `#FFF2CC` |
| Total / locked | `#C6EFCE` |
| Ceiling / warning | `#FCE4D6` |
| Drive + Park band | `#F4B183` |
| Walk buffer | `#DDEBF7` |
| Optional row | `#E8DAEF` |
| Thursday block | `#D6EAF8` |
| Friday block | `#D5F5E3` |
| Saturday block | `#FDEBD0` |
| White body | `#FFFFFF` |

---

## 1. Tab `Final Budget & Checklist`

Sections, top to bottom:

### Executive summary

Rows: Trip dates, Party, Hotel, Vehicle, Route, Grand total (locked base). State the party split with exact ages. State MPG as an assumption and point to the yellow MPG cells.

### Fuel — state-by-state

Columns:

`Leg / state` | `Miles` | `MPG (input)` | `$ / gal (AAA)` | `Gallons` | `Fuel cost` | `Basis`

- `MPG (input)` cells are yellow and share one input (or one input per vehicle).
- `Gallons` formula: `=Miles/MPG`
- `Fuel cost` formula: `=Gallons*Price`
- `FUEL TOTAL` sums miles, gallons, and cost.

### E-ZPass vs cash tolls

Columns:

`Route / plaza` | `E-ZPass / I-PASS` | `Pay online / cash` | `Crossings` | `E-ZPass total` | `Basis`

Rows must include:

- Recommended route total (locked base)
- Fastest / ceiling route components
- Ceiling total
- Difference vs recommended

### Full trip budget

Columns:

`Category` | `Party 1` | `Party 2` | `All $ total` | `Notes / basis`

Rows: Lodging, Attractions (locked portal), Parking, Fuel, Tolls (recommended), Food, Subtotal, **Grand total (locked base)**, each ceiling add, **All-in max ceiling**.

Party columns and totals are formulas. Locked base equals the sum of the locked category totals.

### Ticket links and parking garage addresses

Columns:

`Attraction / stop` | `Lowest-price ticket link` | `Price basis (All N)` | `Deadline / note` | `Parking address · clearance · price · walk`

Hyperlink the ticket page. Parking text uses the garage / lot address.

### AAA / membership fuel and ticket tips

Short rows: perk, link, what it changes. Unconfirmed perks stay out of the locked math.

### Pre-trip call & buy checklist

Exactly the operational list for this trip, typically 14 items. Columns:

`Done` | `Task` | `When` | `Who`

`Done` is a checkbox or `☐`. Include ticket deadlines, holiday-hour calls, Jumu'ah confirmation, bag / cashless reminders, Avoid Tolls, and weather packing.

---

## 2. Tab `Itinerary Gantt`

- Compact, scannable grid. Uniform activity row heights stay in the **34–40 px** band.
- 30-minute grid columns covering the planned day (default `8:00 AM`–`10:00 PM`; extend if a locked block falls outside).
- Left columns: `Day`, `Time`, `Activity`, then two link columns immediately after Activity: `Site` (official homepage) and `Map` (one-tap Google Maps directions, origin omitted, full directional prefix + ZIP). Right column: a short `Notes` summary.
- Long narrative goes in a cell **Note** (hover note) on each Activity cell. Use hover notes, not threaded Comments.
- One color-coded block per day.
- Activity bars use the day color and occupy only non-drive slots.
- Put a **short tag** inside the first cell of a narrow 30-minute bar (`HP`, `Roast`, `360`, `Lunch`, `Jumu'ah`, `Drive`) so letters never stack vertically. The full stop name and note live in that bar's hover note.
- **Drive + Park** is a full-day-height orange vertical band (`#F4B183`) on every row of that day for those time columns. Drive bands never overlap activity bars.
- Walk buffers are light blue (`#DDEBF7`) on the relevant row.
- OPTIONAL rows are tinted `#E8DAEF`. The day's evening note names any optional evening stops and states that they are excluded from locked totals.
- Hover notes carry hours, holiday last entry, grace, height rules, bag rules, parking pin, scheduled-time drive range, leave-by cutoff, and call-aheads.

Below the grid, an ROI table:

`Attraction` | `Ticket $ (portal)` | `Parking $` | `Total $` | `Planned hours` | `ROI $/hr` | `Notes`

Formulas:

- `Total $ = Ticket + Parking`
- `ROI $/hr = Total $ / Planned hours`
- Totals row sums tickets, parking, hours, and reports average `$ / hr`.

Booking Quick List portal prices formula-link to this ticket column.

---

## 3. Tab `Booking Quick List`

Title states dates and party split. Instruction line: click the attraction for the official page; click Book Through for the lowest-price portal.

**Exact 9 columns:**

1. `Day`
2. `Time (CT)` (or the trip's local zone, labeled)
3. `Attraction` — hyperlinked to the official page
4. `Regular Price (All N)`
5. `Portal / Best Price (All N)` — formula-linked to the Gantt price table
6. `Savings ($)` — `=IF(AND(ISNUMBER(D),ISNUMBER(E)),D-E,"")`
7. `Book Through` — hyperlinked to the lowest-price portal
8. `Address`
9. `Quick Note`

Include food, free, prayer, lodging, and OPTIONAL rows so the day reads in order. OPTIONAL paid rows are tinted and excluded from the paid totals. Non-numeric price cells stay blank for savings.

Footer:

- `TOTAL PAID ATTRACTIONS (All N)` summing Regular, Portal, and Savings
- Cross-check row vs Gantt attractions total and Budget locked attractions

---

## 4. Tab `Drive & GPS Stops`

Top warning banner, bold, full width:

`AVOID TOLLS: on every drive, set Google Maps / Waze route options → Avoid tolls … Enter the GARAGE / LOT address below, not the attraction's front door, where they differ.`

Columns:

`Day` | `Time (CT)` | `Stop / Leg` | `Address to Enter (Garage / Lot)` | `Google Maps (one tap)` | `Parking Cost / Clearance / Tip`

- Chronological drive rows and stop rows.
- Address column is the pin the driver should paste.
- Google Maps cell is a one-tap hyperlink (`HYPERLINK` formula or equivalent) that omits origin so the phone starts from current location.
- Day overview rows carry the full-day multi-stop route.
- Highway legs use `avoid=tolls` when that is the recommended route.
- Parking cost, clearance, and a short tip on every stop.
- Every address includes directional prefix (when used), city, state, and 5-digit ZIP.
- OPTIONAL rows are tinted `#E8DAEF` and labeled OPTIONAL.
- Drive rows show the scheduled-time leg range and whether it came from a traffic-aware source or free-flow OSRM plus a buffer.

---

## 5. Tab `Route Maps`

Fifth visible tab, before any hidden Archive tabs. One block per day:

- **Left:** numbered stop table with columns `#`, `Time`, `Stop`, `Verified address` (prefix + ZIP), `Scheduled-time leg range`, `Map` (one-tap link, origin omitted).
- **Right:** an annotated route-map PNG with bold numbered pins `1`, `2`, `3` on the real driving path. OPTIONAL stops use dashed OPT pins. If a long highway leg would squash the city cluster, crop that leg and add a callout.

Map generation uses OSM / static tiles plus OSRM geometry when the network is available, and a coordinate schematic when it is not. Label the source on the image.

Google Sheets embedding: `=IMAGE()` needs a **publicly fetchable URL**. A local or private workbook image is not enough. Otherwise insert the PNG over the cells. Say this on the sheet.

---

## 6. Inline chat route maps and one-tap single-source stops

**CRITICAL.** Google My Maps is secondary on iOS: it is a pin overlay that needs legend switching. Always deliver inline Markdown in chat that pastes cleanly into Apple Notes.

Use the official Maps URLs API. Encode spaces as `%20` or `+`, commas as `%2C`, and waypoint separators as `%7C`.

### Section A — Full-day multi-stop Google Maps routes

One URL per day:

```
https://www.google.com/maps/dir/?api=1&origin=ORIGIN&destination=DEST&travelmode=driving&waypoints=STOP1%7CSTOP2%7CSTOP3&avoid=tolls
```

- `origin` and `destination` are required for the day overview.
- Waypoints are the in-between garage / lot pins, in drive order.
- Include `avoid=tolls` on highway days and whenever Avoid Tolls is the plan.
- Omit `waypoints` only when the day has a single leg.
- Label each URL with the day name and the stop chain in plain text.

### Section B — One-tap single-stop links

Chronological list. Each line:

```
Day Time: [Stop Name](url), short note
```

Single-stop URL — **omit `origin`** so the phone launches turn-by-turn from the current GPS position straight to the parking garage / lot entrance:

```
https://www.google.com/maps/dir/?api=1&destination=GARAGE_OR_LOT&travelmode=driving&avoid=tolls
```

Rules:

- Destination is the garage / lot entrance, not the attraction front door, when they differ.
- District default pin rule: a strip such as a commercial avenue uses one agreed pin for every stop on that strip unless a storefront is the actual destination.
- Add `avoid=tolls` on highway legs. In-city hops may keep it when the trip plan is Avoid Tolls throughout.
- Remind the driver: open Route Options on iOS and confirm Avoid Tolls is on. The URL flag helps; the in-app toggle is the last check.
- Do not wrap these links in a My Maps dependency. The chat block must stand alone.

### Regular vs Portal Markdown table

After the two route sections, include:

`Attraction | Regular (All N) | Portal / Best (All N) | Savings | Book through`

with a totals row.

---

## 7. Optional multi-layer `.kml` export

Desktop Google My Maps backup only.

- Valid KML 2.2 document.
- Exactly one folder per trip day (3 folders for a 3-day trip).
- One style per day, color-coded paddle icons.
- Placemarks in drive order, named with sequence + stop + time window.
- `<address>` is the garage / lot pin.
- Description holds the short operational note.
- XML-escape text (`&`, `<`, `>`). No personal emails, confirmation codes, or private phone numbers of travelers.

---

## 8. Pre-trip checklist and plain Markdown summary

Also emit a short Markdown summary the user can paste without the workbook:

- Dates, party, lodging, vehicle, recommended route
- Locked base and all-in ceiling
- Day-by-day stop list with times
- Ticket buy list with deadlines
- Call list
- Avoid Tolls reminder
- Link back to the inline route sections

The checklist in the workbook and the Markdown checklist must match.
