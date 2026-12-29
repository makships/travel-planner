---
mode: LEAN
audience: SELF
---

# Road trip planner

BYO-LLM family road-trip planner. A chat paste or the Python CLI turns an intake card into a ready-to-drive packet.

## Tech stack

- Python 3.11+
- LiteLLM for the chat path
- openpyxl, PyYAML, httpx, python-dotenv, Pillow
- Public OSRM and OpenStreetMap tiles for route maps
- Google Maps directions URLs with no API key

## Folder structure

- `AGENT.md` — four-phase planner instructions
- `rules/` — funnel, clustering, addresses, timing, prices, food, output contract
- `road_trip_agent/` — CLI, chat, cost/route helpers, exporters
- `examples/` — sanitized Chicago fixture and sample Markdown / KML
- `tests/` — pytest checks for the fixture and exporters
- `docs/` — architecture, FAQ, project brief, diagram sources

## Architectural invariants

- Chat paste and CLI chat load `AGENT.md` and every file in `rules/`.
- Locked trip facts live in YAML. Exporters read that file.
- Workbook totals stay formula-driven.
- Drive pins use the garage or lot when that is the park. One-tap links omit `origin`.
- Street addresses keep the directional prefix where the street uses one, plus city, state, and ZIP.
- Do not commit `.env`, `config.yaml`, generated `.xlsx` files, or generated map PNGs.

## Security rules

- No provider keys in tracked files.
- No traveler emails, confirmation codes, payment details, or traveler phone numbers.
- Public venue names, addresses, and published prices only.

## Status pointers

- Human overview: [`README.md`](README.md)
- Architecture: [`docs/architecture.md`](docs/architecture.md)
- Commands: [`docs/FAQ.md`](docs/FAQ.md)
- Why this exists: [`docs/PROJECT-BRIEF.md`](docs/PROJECT-BRIEF.md)
- Diagram: [`docs/architecture.png`](docs/architecture.png)
- Planner contract: [`AGENT.md`](AGENT.md)
