# Optimization rules

These rules decide the order of stops, the length of blocks, and whether a day is actually driveable.

## Clustering and anti-zigzag

- Group stops by district. Finish one cluster before crossing town.
- A day that jumps west → downtown → west → north is a failed plan, even if each stop is individually attractive.
- Meals sit inside the cluster you are already in, or on the path to the next cluster. Do not cross the city for a meal unless the dietary constraint cannot be met locally.
- Must-include shops, districts, family drop-offs, and prayer or community stops are cluster anchors. Build the day around them, then fill remaining slots from the locked attraction list.
- Hotel is the start and end pin for in-city days. The outbound day starts at origin; the return day ends at origin.

## Holiday closing order

On short-hour days, sort stops by **hard close**, not by ticket price or fame.

1. Confirm that day's posted hours, last entry, and any late-arrival grace separately from regular weekly hours. See `rules/address-and-timing.md`.
2. Visit the earliest hard close first.
3. Then the next close.
4. Then timed-entry tickets that can still be honored after those closes.
5. Never place a 5:00 PM close after a 6:00 PM close "because it is on the way back."

Example pattern: a shop that closes at 5:00 PM, then a cafe that closes at 6:00 PM, then a 5:30 PM timed observation-deck slot that you must arrive for at 5:10–5:20 PM. If the shop and the timed slot conflict, the timed slot wins only after you have either moved the shop earlier or dropped it. Do not "hope the line is short."

## Drive + Park blocks

- Every vehicle move is a scheduled **Drive + Park** block.
- Include unload time, garage entry, and the walk from the pin to the door.
- Typical urban hop: 20–40 minutes. Highway arrival: use realistic winter speed plus one stop.
- Estimate the leg for the **scheduled departure date and time**, including rush hour and holidays. Show a range. Label traffic-aware vs free-flow OSRM plus buffer.
- Drive + Park occupies the day's Driving row on the Gantt. Other rows stay clear during drive time.

## Parking: garage vs front door

- The GPS pin is the **garage or lot entrance**, not the attraction's marketing address, unless the stop is a curb drop-off.
- Check clearance before routing a van or SUV. A 6'3" garage is a failed pin for a tall vehicle; use the taller garage or a surface lot.
- Park once for a walkable cluster when the walk stays inside the walking cap. Paying twice is acceptable if parking once would force a long outdoor walk or a missed close.
- Note evening rates, in/out privileges, and whether the lot is cashless.

## Walking caps

- Extreme wind chill or extreme heat: **1–2 blocks** outdoor walking.
- Mild weather: longer walks are allowed if mobility allows, but still schedule them.
- Districts with a default pin (example: a commercial strip) use one agreed pin for the whole strip unless a specific storefront is the stop.
- **Default district pin rule:** anchor a shopping street or cultural district to one verified flagship stop or agreed pin so Google Maps routing stays deterministic. Use that pin for every stop on the strip unless the user named a different storefront. Example: Devon Ave defaults to `2309 W Devon Ave, Chicago, IL 60659`. Must-include districts from intake use this rule. See `rules/dietary-and-prayer.md`.
- Light-blue walk buffers on the Gantt are scheduled time, not leftover crumbs.

## Timed entry, elevators, and bags

- Single-elevator towers and security screening: arrive 15–20 minutes before the slot.
- Height minimums are hard fails. If anyone in the party is under the minimum, do not book that ride.
- Bag-size bans: plan to leave oversized bags in the vehicle. Say so in the stop note.
- Cashless venues: say so in the stop note.

## Buffers and meals

- Meals are at least 1 hour seated, longer for a buffet or a large party.
- Keep a short buffer after long drives and before timed tickets.
- Do not stack a prayer block, a meal, and a timed ticket with zero slack.

## Return-drive reality checks

Before locking the last day:

- Compute miles and hours on the recommended route, including a fuel or meal stop.
- Apply a winter / holiday slowdown. Do not use empty-road summer ETAs.
- Account for time-zone changes on the arrival clock.
- Publish departure time, route family, and expected arrival clock.
- If arrival is after a stated hard cap (kids' bedtime, next-morning work), shorten the last day or add a night. Do not hide the late arrival.

## Day lock discipline

- Lock one day at a time.
- After a day is locked, later research may change prices or hours; update that day's notes in place. Do not rebuild the whole trip unless a locked constraint broke.
