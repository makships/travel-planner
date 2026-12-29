"""Lightweight LiteLLM orchestrator over AGENT.md, rules, and deterministic tools."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent


def load_config(path: Path | None = None) -> dict[str, Any]:
    config_path = path or (ROOT / "config.yaml")
    if not config_path.exists():
        example = ROOT / "config.example.yaml"
        config_path = example
    with config_path.open(encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    data.setdefault("model", "openai/gpt-4o")
    data.setdefault("temperature", 0.2)
    data.setdefault("max_tokens", 8000)
    data.setdefault("agent_prompt", "AGENT.md")
    data.setdefault("rules_dir", "rules")
    return data


def load_system_prompt(config: dict[str, Any]) -> str:
    prompt_path = ROOT / config["agent_prompt"]
    rules_dir = ROOT / config["rules_dir"]
    chunks = [prompt_path.read_text(encoding="utf-8")]
    if rules_dir.is_dir():
        for rule in sorted(rules_dir.glob("*.md")):
            chunks.append(f"\n\n# FILE: rules/{rule.name}\n\n")
            chunks.append(rule.read_text(encoding="utf-8"))
    chunks.append(
        "\n\nWhen you emit routes, follow rules/output-formats.md exactly: "
        "Section A multi-stop Maps URLs and Section B one-tap single-stop links "
        "that omit origin and pin the garage or lot entrance.\n"
        "Run the attraction funnel in rules/attraction-selection.md before locking days.\n"
        "Audit every street address for directional prefix, city, state, and ZIP "
        "using rules/address-and-timing.md before delivery.\n"
    )
    presets = config.get("user_presets")
    if presets:
        chunks.append("\n\n# user_presets from config.yaml\n\n")
        chunks.append(yaml.safe_dump(presets, sort_keys=False))
        chunks.append(
            "\nTreat user_presets as defaults only. The current intake card wins.\n"
        )
    return "".join(chunks)


def run_chat(config_path: Path | None = None) -> int:
    load_dotenv(ROOT / ".env")
    config = load_config(config_path if config_path and config_path.exists() else None)
    model = os.environ.get("ROAD_TRIP_MODEL", config["model"])
    system_prompt = load_system_prompt(config)

    try:
        from litellm import completion
    except ImportError:
        print("litellm is not installed. pip install -e .")
        return 1

    print(f"Road trip agent · model {model}")
    print("Paste the intake card, or type quit.")
    messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]
    while True:
        try:
            user = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if not user:
            continue
        if user.lower() in {"quit", "exit"}:
            return 0
        messages.append({"role": "user", "content": user})
        try:
            response = completion(
                model=model,
                messages=messages,
                temperature=float(config.get("temperature", 0.2)),
                max_tokens=int(config.get("max_tokens", 8000)),
            )
            text = response.choices[0].message.content or ""
        except Exception as exc:  # noqa: BLE001 — surface provider errors to the operator
            print(f"LLM error: {exc}")
            print("Check config.yaml model and the matching API key in .env.")
            messages.pop()
            continue
        messages.append({"role": "assistant", "content": text})
        print(f"\nAgent:\n{text}")
