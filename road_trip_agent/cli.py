"""Command-line interface for plan export, route rendering, and validation."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from road_trip_agent.costs import summarize_costs
from road_trip_agent.exporters.kml_exporter import export_kml
from road_trip_agent.exporters.markdown_routes import write_routes_markdown
from road_trip_agent.exporters.xlsx_exporter import export_xlsx
from road_trip_agent.routing import PRE_OUTPUT_ADDRESS_CHECKLIST, audit_trip_addresses
from road_trip_agent.trip import TripValidationError, load_trip


def _default_out(trip_path: Path) -> Path:
    return trip_path.parent / "outputs"


def cmd_export(trip_path: Path, out_dir: Path) -> int:
    trip = load_trip(trip_path)
    findings = audit_trip_addresses(trip)
    if findings:
        for item in findings:
            print(f"INVALID ADDRESS: {item['label']}: {item['address']} ({', '.join(item['issues'])})")
        return 1
    out_dir.mkdir(parents=True, exist_ok=True)
    xlsx = export_xlsx(trip, out_dir / "trip_plan.xlsx")
    kml = export_kml(trip, out_dir / "trip_mymaps.kml")
    routes = write_routes_markdown(trip, out_dir / "routes_inline.md")
    summary = summarize_costs(trip)
    print(f"Wrote {xlsx}")
    print(f"Wrote {kml}")
    print(f"Wrote {routes}")
    print(
        "Locked base ${:.2f} · fuel ${:.2f} · portal ${:.2f} · savings ${:.2f}".format(
            summary["budget"]["locked_base"],
            summary["fuel"]["cost"],
            summary["attractions"]["portal"],
            summary["attractions"]["savings"],
        )
    )
    return 0


def cmd_render_routes(trip_path: Path, out_path: Path) -> int:
    trip = load_trip(trip_path)
    write_routes_markdown(trip, out_path)
    print(f"Wrote {out_path}")
    return 0


def cmd_validate(trip_path: Path) -> int:
    trip = load_trip(trip_path)
    summary = summarize_costs(trip)
    errors: list[str] = []
    if summary["fuel"]["cost"] <= 0:
        errors.append("Fuel cost must be positive")
    if summary["attractions"]["portal"] > summary["attractions"]["regular"] + 0.001:
        errors.append("Portal total exceeds regular total")
    if abs(
        summary["attractions"]["regular"]
        - summary["attractions"]["portal"]
        - summary["attractions"]["savings"]
    ) > 0.001:
        errors.append("Savings does not equal regular minus portal")
    locked = summary["budget"]["locked_base"]
    rebuilt = round(
        summary["budget"]["lodging"]
        + summary["budget"]["attractions_portal"]
        + summary["budget"]["parking"]
        + summary["budget"]["fuel"]
        + summary["budget"]["tolls"]
        + summary["budget"]["food"],
        2,
    )
    if abs(locked - rebuilt) > 0.001:
        errors.append("Locked base does not match category sum")
    for item in audit_trip_addresses(trip):
        errors.append(
            f"Address audit failed for {item['label']}: {item['address']} ({', '.join(item['issues'])})"
        )
    if errors:
        for item in errors:
            print(f"INVALID: {item}")
        return 1
    print(
        "VALID · locked base ${:.2f} · fuel ${:.2f} · tolls ${:.2f} vs ${:.2f}".format(
            locked,
            summary["fuel"]["cost"],
            summary["tolls"]["recommended_etc"],
            summary["tolls"]["fastest_toll_ceiling"],
        )
    )
    print("Address checklist:")
    for line in PRE_OUTPUT_ADDRESS_CHECKLIST:
        print(f"- {line}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="road-trip-agent",
        description="BYO-LLM road trip planner: export workbook, KML, and inline routes.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    plan = sub.add_parser("plan", help="Export xlsx, kml, and routes_inline.md")
    plan.add_argument("trip", type=Path)
    plan.add_argument("--out", type=Path, default=None)

    export_all = sub.add_parser("export-all", help="Same as plan")
    export_all.add_argument("trip", type=Path)
    export_all.add_argument("--out", type=Path, default=None)

    routes = sub.add_parser("render-routes", help="Write inline Markdown routes")
    routes.add_argument("trip", type=Path)
    routes.add_argument("--out", type=Path, default=None)

    validate = sub.add_parser("validate", help="Validate trip YAML and cost math")
    validate.add_argument("trip", type=Path)

    chat = sub.add_parser("chat", help="Interactive BYO-LLM planner")
    chat.add_argument("--config", type=Path, default=Path("config.yaml"))
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command in {"plan", "export-all"}:
            out = args.out or _default_out(args.trip)
            return cmd_export(args.trip, out)
        if args.command == "render-routes":
            out = args.out or (_default_out(args.trip) / "routes_inline.md")
            return cmd_render_routes(args.trip, out)
        if args.command == "validate":
            return cmd_validate(args.trip)
        if args.command == "chat":
            from road_trip_agent.agent import run_chat

            return run_chat(args.config)
    except TripValidationError as exc:
        print(f"INVALID: {exc}", file=sys.stderr)
        return 1
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
