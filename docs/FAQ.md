# FAQ — Query Cookbook

Recipes for the usual questions about this planner. Each entry is the question, then the command.

---

## Install

### How do I install the CLI on Windows?

```powershell
git clone https://github.com/makships/travel-planner.git
cd travel-planner
py -3 -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
copy .env.example .env
copy config.example.yaml config.yaml
```

### How do I install the CLI on macOS or Linux?

```bash
git clone https://github.com/makships/travel-planner.git
cd travel-planner
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
cp .env.example .env
cp config.example.yaml config.yaml
```

### Which API key do I set?

Set **one** provider key in `.env`, then put the matching LiteLLM model string in `config.yaml`.

| Provider | Env var | Example `model` |
| --- | --- | --- |
| OpenAI | `OPENAI_API_KEY` | `openai/gpt-4o` |
| Anthropic | `ANTHROPIC_API_KEY` | `anthropic/claude-sonnet-4-5` |
| xAI | `XAI_API_KEY` | `xai/grok-4` |
| Gemini | `GEMINI_API_KEY` | `gemini/gemini-2.0-flash` |
| Groq | `GROQ_API_KEY` | `groq/llama-3.3-70b-versatile` |
| Ollama | none | `ollama/llama3.1` |

---

## Chicago fixture

### How do I check the sample trip without an LLM?

Windows:

```powershell
.\.venv\Scripts\python -m road_trip_agent validate examples/chicago-dec-2026.yaml
.\.venv\Scripts\python -m road_trip_agent export-all examples/chicago-dec-2026.yaml --out examples/outputs
.\.venv\Scripts\python -m road_trip_agent render-routes examples/chicago-dec-2026.yaml --out examples/outputs/routes_inline.md
```

macOS or Linux:

```bash
.venv/bin/python -m road_trip_agent validate examples/chicago-dec-2026.yaml
.venv/bin/python -m road_trip_agent export-all examples/chicago-dec-2026.yaml --out examples/outputs
.venv/bin/python -m road_trip_agent render-routes examples/chicago-dec-2026.yaml --out examples/outputs/routes_inline.md
```

A good `validate` run prints locked base `$1921.54`, fuel `$170.49`, and tolls `$5.00` vs `$53.54`.

### Where do the generated files go?

`export-all` writes `trip_plan.xlsx`, `maps/*.png`, `trip_mymaps.kml`, and `routes_inline.md` into the `--out` folder. Workbooks and map PNGs stay out of git.

### How do I start the chat planner?

```powershell
.\.venv\Scripts\python -m road_trip_agent chat
```

The agent loads `AGENT.md` and `rules/*.md`, then talks to the model named in `config.yaml`.

---

## Zero-code path

### How do I use this without Python?

1. Open `AGENT.md`.
2. Open every file in `rules/`.
3. Paste those files into ChatGPT, Claude, Grok, or Cursor as the system or project instructions.
4. Send one intake card, then answer the two free-form prompts for food and must-include stops.
5. Require the five workbook tabs **and** the inline route Markdown.

---

## Tests

### How do I run the tests?

```powershell
.\.venv\Scripts\python -m pytest
```

```bash
.venv/bin/python -m pytest
```

---

## Diagram

### How do I redraw the architecture picture?

```bash
node docs/design/architecture/render.mjs docs/design/architecture/architecture.layout.mjs --out docs --name architecture
```

Add `--check` to confirm the committed SVG still matches the layout.

---

## Adding to this FAQ

When the same command comes up twice, add it here with the flags that actually worked.
