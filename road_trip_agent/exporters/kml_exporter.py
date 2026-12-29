"""3-layer color-coded KML export for desktop Google My Maps backup."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping
from xml.sax.saxutils import escape

from road_trip_agent.routing import stop_pin

DAY_STYLES = (
    ("style-day-1", "ff794e1f"),
    ("style-day-2", "ff327d2e"),
    ("style-day-3", "ff1b8ac5"),
    ("style-day-4", "ff2e75b6"),
    ("style-day-5", "ff1b4f72"),
)


def _cdata(text: str) -> str:
    cleaned = str(text).replace("]]>", "]] >")
    return f"<![CDATA[{cleaned}]]>"


def render_kml(trip: Mapping[str, Any]) -> str:
    meta = trip["trip"]
    extra_pins = trip.get("district_pins") or {}
    name = escape(str(meta.get("name", "Road trip")))
    description = escape(
        str(
            meta.get(
                "kml_description",
                "Parking-first pins by day. Turn Avoid tolls ON for highway legs.",
            )
        )
    )
    parts = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<kml xmlns="http://www.opengis.net/kml/2.2">',
        "  <Document>",
        f"    <name>{name}</name>",
        f"    <description>{description}</description>",
    ]
    days = trip["days"]
    for index, day in enumerate(days):
        style_id, color = DAY_STYLES[index % len(DAY_STYLES)]
        day_style = day.get("kml_style") or style_id
        day_color = day.get("kml_color") or color
        parts.extend(
            [
                f'    <Style id="{escape(day_style)}">',
                "      <IconStyle>",
                f"        <color>{escape(day_color)}</color>",
                "        <scale>1.1</scale>",
                "        <Icon>",
                "          <href>https://maps.google.com/mapfiles/kml/paddle/wht-blank.png</href>",
                "        </Icon>",
                "      </IconStyle>",
                "    </Style>",
            ]
        )

    for index, day in enumerate(days):
        style_id = day.get("kml_style") or DAY_STYLES[index % len(DAY_STYLES)][0]
        parts.append("    <Folder>")
        parts.append(f"      <name>{escape(str(day.get('kml_name') or day['label']))}</name>")
        sequence = 0
        for stop in day["stops"]:
            if stop.get("kml") is False:
                continue
            sequence += 1
            pin = stop_pin(stop, extra_pins)
            placemark_name = stop.get("kml_name") or f"{sequence}. {stop['name']}"
            note = stop.get("kml_note") or stop.get("note") or ""
            parts.append("      <Placemark>")
            parts.append(f"        <name>{escape(str(placemark_name))}</name>")
            parts.append(f"        <styleUrl>#{escape(style_id)}</styleUrl>")
            parts.append(f"        <address>{escape(pin)}</address>")
            parts.append(f"        <description>{_cdata(note)}</description>")
            coords = stop.get("coords")
            if coords and len(coords) == 2:
                lon, lat = coords
                parts.append("        <Point>")
                parts.append(f"          <coordinates>{lon},{lat},0</coordinates>")
                parts.append("        </Point>")
            parts.append("      </Placemark>")
        parts.append("    </Folder>")

    parts.extend(["  </Document>", "</kml>", ""])
    return "\n".join(parts)


def export_kml(trip: Mapping[str, Any], path: str | Path) -> Path:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_kml(trip), encoding="utf-8")
    return out
