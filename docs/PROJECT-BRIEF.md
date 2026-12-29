# Road trip planner — Project Brief

Why this repo exists, what the packet has to contain, and what stayed fixed.

## Why this was needed

A family road trip fails in small, expensive ways: a missing street directional, a garage pin replaced by the attraction door, a 12-year-old priced as a child at one gate and an adult at another, a holiday last-entry time treated as the posted close, or a drive time taken from an off-peak query. The planner exists so those checks happen before anyone leaves the driveway.

The deliverable is a ready-to-drive packet: a five-tab workbook, inline Google Maps routes, one-tap garage pins, annotated route maps, and an optional My Maps KML file.

## What stayed in scope

1. A prompt pack that works in any chat model: `AGENT.md` plus `rules/*.md`.
2. A BYO-LLM CLI that loads the same prompts and then runs deterministic cost, route, and export tools.
3. A sanitized Chicago Dec 24–26, 2026 fixture that proves the math and the output contract.
4. Phase 2 ideas in `ROADMAP.md`: hotel splits, drive vs fly, fill-up stops. Those modules are listed, not required to plan a trip.

## Decisions that stayed

- Bring your own model. The repo stores no provider key.
- Totals stay formula-driven. A hardcoded savings cell is an unfinished packet.
- Drive links pin the garage or lot when that is the park, and one-tap links omit `origin`.
- Free-flow OSRM is labeled as free-flow plus buffer. It is not presented as a traffic-aware ETA.
- The inline Markdown is the drive-day deliverable. Google My Maps is a desktop backup.
- Fixtures keep public venue facts only. No traveler emails, confirmation codes, or API keys.

## Where to read next

- [`../README.md`](../README.md) — how to run it
- [`architecture.md`](architecture.md) — components and data flow
- [`FAQ.md`](FAQ.md) — commands
- [`../AGENT.md`](../AGENT.md) — the four-phase planner
- [`../rules/output-formats.md`](../rules/output-formats.md) — the packet contract
