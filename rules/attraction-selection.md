# Attraction selection funnel

Use this 6-step funnel in Phase 2, after intake and before any day is locked. The goal is a short, scored list the user can rate in one pass. Do not dump 30 raw ideas and ask the user to sort them.

Must-include shops, districts, family drop-offs, and prayer or community stops from intake are anchors. They enter the funnel as candidates, then survive or fail the same hard filters as paid attractions. See `rules/optimization.md` for the default district pin rule.

---

## Step 1 — Cast a wide net

Collect **20–30 candidates** that match the party's exact ages, interests, weather, and dates.

Search more than one kind of source:

- Official attraction, venue, and city sites (hours, tickets, age and height rules)
- TripAdvisor and Google reviews (recent notes on lines, closures, and kid fit)
- Reddit: `r/roadtrip` plus the local city or regional subreddit
- Seasonal and holiday listings (winter markets, conservatory shows, parade routes, early closes)

Include paid attractions, free anchors, must-include shops, and community stops. A candidate is not a plan yet. Do not schedule anything in this step.

---

## Step 2 — Hard-filter non-starters

Remove non-starters **before** showing the user a shortlist. A candidate is out if any of these are true for the locked dates and party:

- Closed that day, or holiday hours make the visit impossible
- Sold out, or timed entry cannot be had in the only window that fits
- Age or height cutoff fails for anyone in the party (including `18+` evening sessions)
- Extreme weather mismatch (outdoor-only stop in dangerous wind chill, ice, or heat, with no indoor fallback)
- Major off-cluster zigzag that would break the day's geography

Keep a one-line **Ruled out** footer under the shortlist. Name the stop and the reason. Do not hide the filter.

Example footer:

```text
Ruled out: Skyline terrace (outdoor-only; wind chill warning); Late museum session (18+ after 7 PM; party includes ages 8 and 12); Far-west outlet mall (off-cluster zigzag on a 3-stop downtown day).
```

---

## Step 3 — Present a scored Shortlist Table

Show **12–15 picks**, grouped by neighborhood or cluster. Use this exact column set:

`Cluster` | `Attraction` | `Indoor/Outdoor` | `Why It Fits` | `Time Needed` | `Best Time` | `Est. Party Cost (Regular vs. Portal)` | `$/hr ROI` | `Pre-Flags` | `Suggested Tag`

Column rules:

- **Cluster**: the neighborhood or district used for routing, not a vague "city"
- **Indoor/Outdoor**: `Indoor`, `Outdoor`, or `Mixed`
- **Why It Fits**: one line tied to ages, interests, weather, or a must-include from intake
- **Time Needed**: planned on-site time, not including Drive + Park
- **Best Time**: morning, sunset, after a hard close, or a named timed slot
- **Est. Party Cost (Regular vs. Portal)**: whole-party regular price and the best legitimate portal price; use `$0` for free stops
- **$/hr ROI**: party cost ÷ planned hours; parking may be noted in Pre-Flags and folded in when it is material
- **Pre-Flags**: reservations, bag or cashless rules, parking pin, holiday close, height rule
- **Suggested Tag**: `P1` (must-have), `P2` (nice-to-have), or `Backup`

Price every traveler by that venue's own age brackets. See `rules/pricing-and-roi.md`.

### Copy-pasteable Shortlist Table template

```markdown
## Attraction shortlist

| Cluster | Attraction | Indoor/Outdoor | Why It Fits | Time Needed | Best Time | Est. Party Cost (Regular vs. Portal) | $/hr ROI | Pre-Flags | Suggested Tag |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Downtown / Mag Mile | Example observation deck | Indoor | Skyline after sunset; timed entry | 1.25 hr | 5:30 PM slot | $265 vs $215 | $172/hr | Timed ticket; 42" min; arrive 15 min early; garage pin | P1 |
| West Side | Example conservatory | Indoor | Weather-proof morning anchor | 1.50 hr | 10:00 AM | $40 vs $40 | $27/hr | Call to confirm holiday hours; free lot | P1 |
| North Side | Example shopping street | Mixed | Must-include district from intake | 1.00 hr | After lunch | $0 vs $0 | — | Default district pin; street parking; hard close 5 PM | P2 |
| Suburb | Example evening museum | Indoor | Rain backup if the afternoon stop slips | 2.00 hr | 4:30 PM | $246 vs $142 | $71/hr | Peak-day price; cashless; bag limit; paid lot | Backup |

Ruled out: [stop] ([reason]); [stop] ([reason]).
```

Replace the example rows with researched candidates. Keep 12–15 rows. Group visually by `Cluster`.

---

## Step 4 — One-pass user rating

Ask the user to rate the shortlist once:

| Rating | Meaning |
| --- | --- |
| `1` | Must-have |
| `2` | Nice-to-have |
| `3` | Low priority |
| `Drop` | Do not plan |

Accept a compact reply such as `Observation deck 1, conservatory 1, shopping street 2, evening museum Drop`.

Ask **at most 1–2 tiebreaker questions**, and only when two picks compete for the same evening or weather slot. Do not reopen the whole shortlist. Do not ask the user to rebuild clusters.

If the user already named must-dos on the intake card, treat those as `1` unless a hard filter later fails.

---

## Step 5 — Fit Check

Stress-test the rated list before locking. Show two compact scenarios:

- **Scenario A (P1 only)** — every `1` / must-have, plus required meals, prayer or community stops, and Drive + Park
- **Scenario B (P1 + P2)** — Scenario A plus the `2` / nice-to-have picks that still fit

For each scenario, state:

- Exact party cost (portal / best price, plus parking that the scenario adds)
- Drive and parking impact (extra hops, second garage, clearance)
- Return-arrival impact (clock time, time zone, driving cap)
- What gets squeezed (meal under 1 hour, walk over the weather cap, prayer under 1 hour, missed hard close)
- Pairing or order swaps (hard early closes first; park-once clusters; indoor swap if weather turns)

If Scenario B breaks a meal, a prayer block, a hard close, or the return-arrival cap, keep Scenario A and move the squeezed `P2` picks to Backup.

---

## Step 6 — Lock the final attraction list

Lock the surviving list. That list feeds:

- Tab 1 `Budget & Checklist`
- Tab 2 `Gantt`
- Tab 3 `Phone View`
- Tab 4 `Bookings`
- Tab 5 `Drive & GPS`
- Tab 6 `Route Maps`
- Inline Google Maps routes (Section A multi-stop days and Section B one-tap garage pins)

Dropped picks and unused Backups move to a **Bench / Rainy-Day Backup** note. Do not leave them half-scheduled on the Gantt.

After the lock, follow Phase 3 and Phase 4 in `AGENT.md`. Do not restart the funnel unless the user changes a locked constraint or a hard filter fails on re-check.
