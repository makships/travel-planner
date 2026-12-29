# Road trip planner

A BYO-LLM planner that turns a family road trip into a ready-to-drive packet: a 6-tab workbook, inline Google Maps routes, one-tap garage pins, annotated route maps, and an optional My Maps KML file.

The agent follows a 4-phase flow: free-form intake, attraction funnel plus research, day-by-day lock, then final delivery. Phase 2 post-MVP ideas live in [`ROADMAP.md`](ROADMAP.md) and are listed for later work.

Use it in either of two ways:

- **Zero-code:** paste `AGENT.md` and `rules/*.md` into ChatGPT, Claude, Grok, or Cursor.
- **BYO-LLM CLI:** clone this repo, plug in your own API key, and run the Python tools.

The Chicago Dec 24–26, 2026 fixture is a sanitized reference trip. It contains public venue names, addresses, and published prices only.

## Architecture

![Architecture](docs/architecture.png)

A person pastes the prompt pack into any chat model, or runs the Python CLI with their own API key. Both paths lock a trip YAML. Deterministic helpers then compute costs, Maps URLs, drive ranges, and route maps, and write the workbook, inline routes, annotated PNGs, and optional KML.

The formal write-up is [`docs/architecture.md`](docs/architecture.md). Re-render the picture with `node docs/design/architecture/render.mjs docs/design/architecture/architecture.layout.mjs --out docs --name architecture`. Add `--check` to verify that `docs/architecture.svg` matches the layout.

## What you get

1. `Budget & Checklist` — executive summary, state-by-state fuel with a yellow MPG input, E-ZPass vs cash tolls, party-split budget, ticket links, membership tips, and a 14-item call/buy checklist.
2. `Gantt` — clean 30-minute grid, category colors, merged activity bars, driving bars only on each day's Driving row, Status dropdown, Group cost bars, sunset shading, and attraction ROI (`$/hr`).
3. `Phone View` — per-day stop list with time, lock markers, one-tap Map links, and one-line tips for a phone screen.
4. `Bookings` — nine columns, official and portal hyperlinks, and the savings formula `=IF(AND(ISNUMBER(D),ISNUMBER(E)),D-E,"")`.
5. `Drive & GPS` — **AVOID TOLLS** banner, garage/lot pins with directional prefix and ZIP, scheduled-time leg ranges, and one-tap Google Maps links. OPTIONAL rows are tinted.
6. `Route Maps` — one block per day: numbered stop table plus an annotated map with numbered pins, dashed OPT pins, and a highway-leg callout when needed.
6. Inline chat Markdown with full-day multi-stop routes and one-tap single-stop links that omit `origin`.
7. Optional 3-layer color-coded `.kml` for desktop Google My Maps.

Google My Maps is a desktop backup. On iOS it is a pin overlay that needs legend switching. The inline Markdown is the drive-day deliverable and pastes cleanly into Apple Notes.

## A. Zero-code LLM prompt users

1. Open [`AGENT.md`](AGENT.md).
2. Open every file in `rules/`:
   - [`rules/attraction-selection.md`](rules/attraction-selection.md)
   - [`rules/optimization.md`](rules/optimization.md)
   - [`rules/address-and-timing.md`](rules/address-and-timing.md)
   - [`rules/pricing-and-roi.md`](rules/pricing-and-roi.md)
   - [`rules/output-formats.md`](rules/output-formats.md)
   - [`rules/dietary-and-prayer.md`](rules/dietary-and-prayer.md)
3. Paste those files into ChatGPT, Claude, Grok, or Cursor as the system / project instructions.
4. Send one intake card: origin, destination, dates, exact ages, vehicle MPG or EV efficiency, toll transponder, memberships, driving cap, budget, interests, mobility, and lodging.
5. Answer the two free-form prompts: food preferences, then must-include shops, districts, family stops, and prayer or community stops.
6. Expect the 6-step attraction funnel: a scored shortlist, one rating pass, a P1 vs P1+P2 fit check, then a locked list.
7. Require the model to return the six workbook tabs **and** the inline route Markdown. Treat the chat routes as the drive-day deliverable.

The 4-phase flow is:

1. **Intake** — one card, plus free-form food and must-include stops
2. **Funnel and research** — `rules/attraction-selection.md`, then hours, prices, weather, and prayer checks
3. **Lock one day at a time** — cluster, schedule Drive + Park, keep meals and community stops intact
4. **Finalize** — 6-tab workbook, inline routes, optional KML, checklist

[`rules/output-formats.md`](rules/output-formats.md) is the contract. A hardcoded total, a blank savings cell on a paid row, or a drive pin at the attraction front door instead of the garage means the packet still needs those fixes.

## B. BYO-LLM Python CLI users

Requires Python 3.11+.

### Windows PowerShell

```powershell
git clone https://github.com/makships/travel-planner.git
cd travel-planner
py -3 -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
copy .env.example .env
copy config.example.yaml config.yaml
```

### macOS or Linux

```bash
git clone https://github.com/makships/travel-planner.git
cd travel-planner
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
cp config.example.yaml config.yaml
```

Set **one** provider key in `.env`:

| Provider | Env var | Example `model` in `config.yaml` |
| --- | --- | --- |
| OpenAI | `OPENAI_API_KEY` | `openai/gpt-4o` |
| Anthropic | `ANTHROPIC_API_KEY` | `anthropic/claude-sonnet-4-5` |
| xAI | `XAI_API_KEY` | `xai/grok-4` |
| Gemini | `GEMINI_API_KEY` | `gemini/gemini-2.0-flash` |
| Groq | `GROQ_API_KEY` | `groq/llama-3.3-70b-versatile` |
| Ollama | none | `ollama/llama3.1` |

Swap the model string and the matching key. LiteLLM routes the call.

### Deterministic export (no LLM required)

The Chicago fixture already contains the locked plan. Export it directly.

Windows:

```powershell
.\.venv\Scripts\python -m road_trip_agent validate examples/chicago-dec-2026.yaml
.\.venv\Scripts\python -m road_trip_agent export-all examples/chicago-dec-2026.yaml --out examples/outputs
.\.venv\Scripts\python -m road_trip_agent render-routes examples/chicago-dec-2026.yaml --out examples/outputs/routes_inline.md
```

macOS or Linux:

```bash
python -m road_trip_agent validate examples/chicago-dec-2026.yaml
python -m road_trip_agent export-all examples/chicago-dec-2026.yaml --out examples/outputs
python -m road_trip_agent render-routes examples/chicago-dec-2026.yaml --out examples/outputs/routes_inline.md
```

`export-all` writes:

- `trip_plan.xlsx` (generated locally; not committed)
- `maps/*.png` route maps (generated locally; not committed)
- `trip_mymaps.kml`
- `routes_inline.md`

Reference numbers from the Chicago fixture:

| Check | Value |
| --- | --- |
| Fuel | `$170.49` |
| Tolls, recommended E-ZPass vs I-90/Skyway ceiling | `$5.00` vs `$53.54` |
| Portal / regular / savings | `$724.09` / `$944.19` / `$220.10` |
| Locked base | `$1,921.54` |

### Interactive chat

```powershell
.\.venv\Scripts\python -m road_trip_agent chat
```

```bash
python -m road_trip_agent chat
```

The agent loads `AGENT.md` and `rules/*.md`, then talks to the model named in `config.yaml`. Optional `user_presets` in `config.yaml` can default a repeat user's food or community stops; leave them unset for a new user. Use the CLI exporters after the trip YAML is locked so totals stay formula-driven.

## Inline route example

Section A is one multi-stop URL per day:

```text
https://www.google.com/maps/dir/?api=1&origin=Columbus%2C%20OH&destination=10300%20W%20Higgins%20Rd%2C%20Rosemont%2C%20IL%2060018&travelmode=driving&waypoints=2817%20W%20Belden%20Ave%2C%20Chicago%2C%20IL%2060647%7C156%20E%20Chicago%20Ave%2C%20Chicago%2C%20IL%2060611%7C2309%20W%20Devon%20Ave%2C%20Chicago%2C%20IL%2060659&avoid=tolls
```

Section B is a chronological one-tap list. Origin is omitted so the phone starts from the current location and drives to the garage or lot:

```text
Thu Dec 24 4:00–4:35 PM: [Harry Potter Shop Chicago](https://www.google.com/maps/dir/?api=1&destination=156%20E%20Chicago%20Ave%2C%20Chicago%2C%20IL%2060611&travelmode=driving&avoid=tolls), shared Mag Mile garage
```

Devon Ave stops use the default pin `2309 W Devon Ave, Chicago, IL 60659`. After opening a highway link, confirm **Avoid tolls** in the phone's Route Options.

See [`examples/outputs/routes_inline.md`](examples/outputs/routes_inline.md) for the full Chicago packet.

## Planning rules worth keeping

- Price every traveler by exact age. A 12-year-old is an adult at some gates and a youth at others.
- Lock one day at a time. Cluster stops.
- On holiday hours, hit the hard early close first. Check last entry and any grace period separately from regular hours.
- Every street pin needs the directional prefix where the street uses one, plus city, state, and 5-digit ZIP. A missing `N` can geocode to the wrong suburb.
- Drive times are ranges for the scheduled departure, labeled traffic-aware or free-flow OSRM plus buffer. Timed slots get a leave-by cutoff from the upper bound.
- OPTIONAL stops stay tinted and out of locked budget totals.
- Schedule Drive + Park, including unload time. Meals are at least one hour.
- In extreme wind chill or heat, cap outdoor walking at 1–2 blocks.
- Run the attraction funnel before locking days. See [`rules/attraction-selection.md`](rules/attraction-selection.md).
- Collect food and must-include shops or prayer stops in free form.
- Friday Jumu'ah, or another named worship window, gets a verified time and at least one hour on site.
- Compare official gate price with advance and third-party portals. Watch peak-day pricing.
- Compare the recommended E-ZPass route with the fastest toll ceiling.
- Phase 2 ideas (hotel splits, drive vs fly, fill-up stops) are listed in [`ROADMAP.md`](ROADMAP.md).

## Layout

```
travel-planner/
├── AGENT.md + rules/*.md     prompt layer (works in any LLM chat)
├── road_trip_agent/          CLI, chat, cost/route helpers, exporters
├── examples/                 sanitized Chicago fixture and sample outputs
├── tests/                    pytest checks
├── docs/                     architecture, FAQ, project brief, diagram sources
├── CLAUDE.md                 agent-facing notes
├── LICENSE                   MIT
└── README.md
```

## Docs

- [`docs/architecture.md`](docs/architecture.md) — components, data flow, and invariants
- [`docs/FAQ.md`](docs/FAQ.md) — install, export, chat, and diagram commands
- [`docs/PROJECT-BRIEF.md`](docs/PROJECT-BRIEF.md) — why the packet has this shape
- [`AGENT.md`](AGENT.md) — the four-phase planner
- [`ROADMAP.md`](ROADMAP.md) — Phase 2 ideas

## Tests

```powershell
.\.venv\Scripts\python -m pytest
```

```bash
pytest
```

The suite checks Chicago fuel, tolls, party tickets, savings, locked base, Maps URL encoding, address audit, scheduled drive ranges, sunset math, optional-row totals, KML folders, workbook formulas, Gantt driving bars, Phone View, Status validation, Route Maps, and the inline route sections.

GitHub Actions runs the suite on every pull request into `main`. When the tests pass, [`.github/workflows/auto-merge-agent-prs.yml`](.github/workflows/auto-merge-agent-prs.yml) merges pull requests from `cursor/` branches in this repo. Draft pull requests and pull requests from forks stay open.

## License

MIT. See [`LICENSE`](LICENSE).
