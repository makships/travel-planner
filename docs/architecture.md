# Road trip planner — Architecture

System-level architecture: data flow, components, invariants, and threat model. Updated only when the architecture materially changes.

For why this repo exists, see [`PROJECT-BRIEF.md`](PROJECT-BRIEF.md). For agent-facing notes, see [`../CLAUDE.md`](../CLAUDE.md). The planning contract itself lives in [`../AGENT.md`](../AGENT.md) and [`../rules/`](../rules/).

---

## Data flow

Two entry paths produce the same packet. The zero-code path pastes the prompt files into a chat model. The CLI path loads those same files, talks to a model through LiteLLM, then runs the deterministic exporters on a locked trip YAML.

```
Zero-code
  AGENT.md + rules/*.md
       │  pasted into ChatGPT, Claude, Grok, or Cursor
       ▼
  intake → attraction funnel → lock one day at a time
       │
       ▼
  6-tab workbook notes + inline Google Maps routes
  (the model computes the same numbers the CLI would)

CLI
  config.yaml + .env (one provider key)
       │
       ▼
  python -m road_trip_agent chat
       │  LiteLLM → chosen model
       │  system prompt = AGENT.md + rules/*.md
       ▼
  locked trip YAML  (examples/chicago-dec-2026.yaml is the reference)
       │
       ├── validate     cost math + address audit
       ├── export-all   xlsx, KML, routes_inline.md, maps/*.png
       └── render-routes
              │
              ▼
         costs.py     fuel, tolls, party split, savings, ROI
         routing.py   Maps URLs, district pins, address audit, OSRM helper
         timing.py    scheduled-time drive ranges and leave-by cutoffs
         maps.py      OSM / OSRM route-map PNGs, offline schematic fallback
              │
              ▼
         exporters/xlsx_exporter.py
         exporters/markdown_routes.py
         exporters/kml_exporter.py
```

The Chicago fixture already contains a locked plan, so `validate` and `export-all` run with no LLM call.

## Components

| Component | Responsibility | Reads from | Writes to |
|---|---|---|---|
| `AGENT.md` | Four-phase planner instructions | intake card | the chat reply |
| `rules/*.md` | Funnel, clustering, addresses, timing, prices, food, output contract | `AGENT.md` | the chat reply |
| `config.example.yaml` | Model string, prompt paths, OSRM URL, optional `user_presets` | copied to `config.yaml` | local config, gitignored |
| `.env.example` | Names of provider keys | copied to `.env` | local secrets, gitignored |
| `road_trip_agent/agent.py` | Loads the prompt pack and runs LiteLLM chat | `config.yaml`, `.env`, `AGENT.md`, `rules/` | terminal chat |
| `road_trip_agent/cli.py` | `plan`, `export-all`, `render-routes`, `validate`, `chat` | trip YAML | output folder |
| `road_trip_agent/trip.py` | Loads and lightly validates trip YAML | `examples/*.yaml` | in-memory trip |
| `road_trip_agent/costs.py` | Fuel, tolls, party split, savings, ROI, locked base | trip YAML | cost summary |
| `road_trip_agent/routing.py` | Google Maps URLs, district default pins, address audit, OSRM helper | trip YAML, optional OSRM | URLs and audit findings |
| `road_trip_agent/timing.py` | Drive ranges, leave-by cutoffs, holiday last entry, and local sunset | trip YAML | labeled ranges and sunset times |
| `road_trip_agent/maps.py` | Annotated day-map PNGs | stop coordinates, OSM tiles, OSRM geometry | `maps/*.png` |
| `road_trip_agent/exporters/xlsx_exporter.py` | Six-tab workbook with formulas | trip YAML, cost helpers, map PNGs | `trip_plan.xlsx` |
| `road_trip_agent/exporters/markdown_routes.py` | Section A multi-stop URLs and Section B one-tap links | trip YAML, routing helpers | `routes_inline.md` |
| `road_trip_agent/exporters/kml_exporter.py` | Three-layer color-coded KML | trip YAML | `trip_mymaps.kml` |
| `examples/chicago-dec-2026.yaml` | Sanitized reference trip | public venue facts | exporters and tests |
| `tests/` | Cost, routing, address, timing, and export checks | Chicago fixture | pytest result |

## Storage layers

| Layer | Authoritative? | Where | Invariant |
|---|---|---|---|
| Prompt pack | Yes, for planning rules | `AGENT.md`, `rules/*.md` | Chat paste and CLI chat load the same files |
| Trip YAML | Yes, for a locked plan | `examples/*.yaml` or a user-written file | Exporters read this file; they do not invent prices |
| Local config | Yes, for one machine | `config.yaml`, `.env` | Gitignored. Example files stay in the repo with empty keys |
| Generated packet | No | `trip_plan.xlsx`, `maps/*.png`, `routes_inline.md`, `.kml` | Workbooks and map PNGs stay out of git. The Chicago Markdown and KML samples are committed |
| Chicago reference numbers | Yes, for the fixture | tests and README | Fuel `$170.49`, tolls `$5.00` vs `$53.54`, portal `$724.09`, savings `$220.10`, locked base `$1,921.54` |

## External dependencies

| System | Purpose | Auth | Failure mode |
|---|---|---|---|
| Chosen LLM via LiteLLM | Chat planning | One provider key in `.env`, or none for local Ollama | Chat prints the provider error and keeps the session open |
| Public OSRM (`router.project-osrm.org`) | Free-flow miles and route geometry | None | Timing and maps fall back to a labeled buffer or a schematic |
| OpenStreetMap tiles | Basemap for route PNGs | None; requests send a descriptive User-Agent | Map export draws an offline schematic and labels the source |
| Google Maps directions URLs | Drive-day links | None | Links still open; the driver confirms Avoid tolls in Route Options |

OSRM is free-flow. The rules require the packet to label that source and apply a rush-hour or holiday buffer. The packet does not call a free-flow minute a traffic-aware ETA.

## Threat model

- **A provider key in git:** `.env` and `config.yaml` are gitignored. `.env.example` holds empty values only.
- **Traveler identity in the repo:** fixtures use public venue names, addresses, and published prices. The rules forbid personal emails, confirmation codes, payment details, and traveler phone numbers.
- **A missing directional or ZIP:** `routing.py` audits street addresses before export. A missing `N` can geocode to the wrong suburb.
- **A garage pin replaced by a front door:** drive links use the garage or lot entrance when that is the park-once pin.
- **Hardcoded workbook totals:** savings and locked-base cells stay formula-driven. Tests fail on formula-error strings.
- **A My Maps link as the only route deliverable:** the inline Markdown is the drive-day packet. KML is a desktop backup.

## Invariants

- Price every traveler by exact age. A 12-year-old is an adult at some gates and a youth at others.
- Lock one day at a time. Cluster stops. Drive pins use the garage or lot when that is the park.
- Every street pin keeps the directional prefix where the street uses one, plus city, state, and 5-digit ZIP.
- Single-stop Maps links omit `origin` so the phone starts from the current location.
- OPTIONAL stops stay tinted and out of locked budget totals.
- Secrets, local config, generated workbooks, and generated map PNGs stay out of git.
- The Chicago fixture stays sanitized: public venues and published prices only.
