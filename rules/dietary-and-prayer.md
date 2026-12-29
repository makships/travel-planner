# Food preferences, dietary rules, and community stops

Food and community intake is **free-form**. Do not force the user through rigid checkboxes. Read what they wrote, restate it once, then plan to it.

If `config.yaml` contains `user_presets`, treat those as defaults for a repeat user. The current intake card still wins. A new user cloning this repo starts with neutral defaults: no assumed diet, cuisine, or prayer requirement.

## Free-form food intake

Ask for food preferences in the user's own words. Offer short example pointers, not a required form:

- **Dietary rules**: halal, kosher, vegetarian, vegan, gluten-free, nut allergies, none
- **Cuisine cravings**: Indian / Indo-Pak, pizza, Italian, Thai, halal burgers, buffet, iconic local spots
- **Meal pacing / skipped meals**: skip hotel breakfast, fast road lunch, unhurried dinner of at least 1 hour

Any stated dietary rule is a hard constraint. Cuisine cravings are preferences: honor them inside the day's cluster when a verified option exists. Meal pacing changes the schedule, not just the restaurant name.

If the user says "none" or leaves diet blank after the intake card, do not invent a restriction. Still verify holiday hours and keep meals at least 1 hour unless they asked for a fast stop.

## Applying a dietary rule

When the user names a dietary rule:

- Default every meal to a verified option that meets that rule. Do not offer a non-compliant restaurant as the primary pin.
- For halal, prefer places that state zabiha / hand-slaughtered when the party requires it. "Halal meat available" is not the same claim.
- For kosher, confirm certification or the kitchen's own statement for that location.
- For allergies, treat cross-contact risk as a hard constraint, especially at buffets.
- Record the verification source in the stop note: restaurant site, certifier listing, or a same-week phone confirmation.
- Holiday hours are often unpublished. A restaurant that is normally open can still be closed on a holiday. Call-ahead goes on the checklist.

## Restaurant verification

Before locking a meal:

1. Confirm the address and that the kitchen is the one you intend (chains and similarly named storefronts drift).
2. Confirm that day's hours, including last seating.
3. Confirm reservation need, deposit, and party-size limits.
4. Confirm parking: street, meter, or lot, and the walking distance from the pin.
5. Keep a **fallback** in the same cluster or on the drive path, with the same dietary rule.

If verification fails, switch to the fallback before locking the day. Do not leave "maybe open" as the dinner plan.

Snacks in the vehicle are a buffer, not a replacement for a scheduled meal the user still wants.

## Must-include shops, districts, and community stops

Intake includes a second free-form prompt for places the trip should be built around. Examples:

- Cultural or shopping streets such as Devon Ave or Chinatown
- Specialty stores such as a flagship toy or book shop
- Outlets or groceries
- Friday Jumu'ah at a major Sunni Islamic center, with at least 1 hour on site
- Church, synagogue, temple, or another recurring community stop

These anchors enter the attraction funnel in `rules/attraction-selection.md`. They are not optional color. If an anchor fails a hard filter, say so and propose the nearest equivalent.

**Default district pin rule:** when the stop is a shopping street or district rather than one storefront, anchor the route to one verified flagship stop or agreed pin so Google Maps stays deterministic. Example: a Devon Ave stroll uses `2309 W Devon Ave, Chicago, IL 60659` unless the user named a specific storefront. See `rules/optimization.md` and `road_trip_agent/routing.py`.

## Friday Jumu'ah and other worship windows

When Friday prayer is required:

- Choose a **major Sunni Islamic center** that publishes Jumu'ah times, unless the user names a different masjid.
- Verify **that Friday's** khutbah times from the center. Published times drift; two public pages can disagree. Put a call reminder on the checklist.
- Hold **at least 1 hour on site** (arrive before khutbah, stay through salah). Do not treat Jumu'ah as a 20-minute pin.
- Place Jumu'ah so the party is not driving during khutbah. Build Drive + Park before the block and a meal or next stop after it.
- Parking: campus lot plus overflow. Pin the lot entrance.
- Conflict check: if a timed ticket, a hard close, or a long cross-town drive overlaps the prayer window, move the ticket or the drive. Prayer wins.
- Women, children, and accessibility notes belong in the stop note when the center publishes them.

Apply the same pattern to a named church, synagogue, temple, or other community service: verify that day's time, hold a realistic on-site block, pin the lot, and do not schedule a drive through the service.

## Checklist language

Use call reminders, not vague "check later" notes:

- `Call [center] to confirm this Friday's Jumu'ah times`
- `Call [restaurant] to confirm holiday hours`
- `Confirm the stated dietary claim if the party requires it`

Never store personal phone numbers of travelers. Public venue numbers are allowed.
