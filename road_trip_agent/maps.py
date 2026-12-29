"""Annotated route-map PNGs from OSM tiles, OSRM geometry, or an offline schematic."""

from __future__ import annotations

import math
from io import BytesIO
from pathlib import Path
from typing import Any, Mapping, Sequence

import httpx
from PIL import Image, ImageDraw, ImageFont

from road_trip_agent.routing import DEFAULT_OSRM, stop_pin

TILE_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
USER_AGENT = "road-trip-agent/1.1 (route map export; offline schematic fallback)"
TILE_SIZE = 256


def _font(size: int) -> ImageFont.ImageFont:
    try:
        return ImageFont.truetype("DejaVuSans-Bold.ttf", size)
    except OSError:
        return ImageFont.load_default()


def day_map_stops(day: Mapping[str, Any], extra_pins: Mapping[str, str] | None = None) -> list[dict[str, Any]]:
    """Numbered stops for one day, including optional rows and highway endpoints."""
    coords_by_pin: dict[str, tuple[float, float]] = {}
    for stop in day.get("stops") or []:
        coords = stop.get("coords")
        if coords and len(coords) == 2:
            try:
                pin = stop_pin(stop, extra_pins)
            except ValueError:
                pin = str(stop.get("address") or "")
            coords_by_pin[pin] = (float(coords[0]), float(coords[1]))

    stops: list[dict[str, Any]] = []
    number = 0
    for stop in day.get("stops") or []:
        kind = str(stop.get("kind", "")).lower()
        coords = stop.get("coords")
        highway = bool(stop.get("highway"))
        if kind == "drive" and not highway and not stop.get("map_pin"):
            continue
        if kind == "drive" and not coords and not highway:
            continue
        try:
            pin = stop_pin(stop, extra_pins)
        except ValueError:
            continue
        if coords and len(coords) == 2:
            lon, lat = float(coords[0]), float(coords[1])
        elif pin in coords_by_pin:
            lon, lat = coords_by_pin[pin]
        else:
            continue
        number += 1
        stops.append(
            {
                "number": number,
                "name": stop.get("name", "Stop"),
                "time": stop.get("time", ""),
                "pin": pin,
                "lon": lon,
                "lat": lat,
                "optional": bool(stop.get("optional")),
                "highway": highway,
                "leg_range": stop.get("leg_range") or "",
                "range_source": stop.get("range_source") or "",
            }
        )
    return stops


def _haversine_miles(a: tuple[float, float], b: tuple[float, float]) -> float:
    lon1, lat1 = map(math.radians, a)
    lon2, lat2 = map(math.radians, b)
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 3958.8 * 2 * math.asin(min(1.0, math.sqrt(h)))


def city_cluster(stops: Sequence[Mapping[str, Any]]) -> tuple[list[Mapping[str, Any]], str | None]:
    """Drop a far highway endpoint so city stops are not squished. Return a callout."""
    if len(stops) < 2:
        return list(stops), None
    points = [(float(s["lon"]), float(s["lat"])) for s in stops]
    long_leg = None
    cropped_name = None
    for index in range(1, len(points)):
        miles = _haversine_miles(points[index - 1], points[index])
        if miles >= 40:
            long_leg = (
                f"Highway leg cropped: {stops[index - 1]['name']} → {stops[index]['name']} "
                f"(~{miles:.0f} mi). City stops stay readable."
            )
            cropped_name = stops[index - 1]["name"] if stops[index - 1].get("highway") else stops[index]["name"]
            break
    if not long_leg:
        highway_stops = [stop for stop in stops if stop.get("highway")]
        if highway_stops and len(stops) > len(highway_stops):
            far = highway_stops[0]
            others = [stop for stop in stops if stop is not far]
            if others:
                miles = min(
                    _haversine_miles(
                        (float(far["lon"]), float(far["lat"])),
                        (float(stop["lon"]), float(stop["lat"])),
                    )
                    for stop in others
                )
                if miles >= 40:
                    long_leg = (
                        f"Highway leg cropped: {far['name']} (~{miles:.0f} mi from the city cluster). "
                        "City stops stay readable."
                    )
                    cropped_name = far["name"]
    if not long_leg:
        return list(stops), None
    kept = [stop for stop in stops if stop.get("name") != cropped_name and not stop.get("highway")]
    if len(kept) < 2:
        kept = [stop for stop in stops if not stop.get("highway")] or list(stops)
    return kept, long_leg


def fetch_osrm_geometry(
    points: Sequence[tuple[float, float]],
    *,
    client: httpx.Client | None = None,
    base_url: str = DEFAULT_OSRM,
) -> list[tuple[float, float]] | None:
    if len(points) < 2:
        return None
    coords = ";".join(f"{lon},{lat}" for lon, lat in points)
    url = f"{base_url.rstrip('/')}/route/v1/driving/{coords}?overview=full&geometries=geojson"
    try:
        if client is not None:
            response = client.get(url, timeout=8.0)
        else:
            with httpx.Client(timeout=8.0, headers={"User-Agent": USER_AGENT}) as owned:
                response = owned.get(url)
        response.raise_for_status()
        geometry = response.json()["routes"][0]["geometry"]["coordinates"]
        return [(float(lon), float(lat)) for lon, lat in geometry]
    except Exception:  # noqa: BLE001 — offline schematic is the fallback
        return None


def _lonlat_to_world(lon: float, lat: float, zoom: int) -> tuple[float, float]:
    scale = TILE_SIZE * (2**zoom)
    x = (lon + 180.0) / 360.0 * scale
    lat_rad = math.radians(max(min(lat, 85.0511), -85.0511))
    y = (1.0 - math.log(math.tan(lat_rad) + 1.0 / math.cos(lat_rad)) / math.pi) / 2.0 * scale
    return x, y


def _choose_zoom(points: Sequence[tuple[float, float]], width: int, height: int) -> int:
    if len(points) < 2:
        return 13
    lons = [p[0] for p in points]
    lats = [p[1] for p in points]
    for zoom in range(14, 8, -1):
        xs = [_lonlat_to_world(lon, lat, zoom)[0] for lon, lat in points]
        ys = [_lonlat_to_world(lon, lat, zoom)[1] for lon, lat in points]
        if (max(xs) - min(xs) < width - 80) and (max(ys) - min(ys) < height - 100):
            return zoom
    _ = (lons, lats)
    return 10


def _fetch_tile(zoom: int, tile_x: int, tile_y: int, client: httpx.Client) -> Image.Image | None:
    n = 2**zoom
    if tile_x < 0 or tile_y < 0 or tile_x >= n or tile_y >= n:
        return None
    url = TILE_URL.format(z=zoom, x=tile_x, y=tile_y)
    try:
        response = client.get(url, timeout=8.0)
        response.raise_for_status()
        return Image.open(BytesIO(response.content)).convert("RGB")
    except Exception:  # noqa: BLE001
        return None


def _osm_basemap(
    points: Sequence[tuple[float, float]],
    size: tuple[int, int],
    client: httpx.Client,
) -> tuple[Image.Image, int, float, float] | None:
    if not points:
        return None
    width, height = size
    zoom = _choose_zoom(points, width, height)
    worlds = [_lonlat_to_world(lon, lat, zoom) for lon, lat in points]
    min_x = min(p[0] for p in worlds)
    max_x = max(p[0] for p in worlds)
    min_y = min(p[1] for p in worlds)
    max_y = max(p[1] for p in worlds)
    center_x = (min_x + max_x) / 2
    center_y = (min_y + max_y) / 2
    origin_x = center_x - width / 2
    origin_y = center_y - height / 2
    tile_x0 = int(math.floor(origin_x / TILE_SIZE))
    tile_y0 = int(math.floor(origin_y / TILE_SIZE))
    tile_x1 = int(math.floor((origin_x + width) / TILE_SIZE))
    tile_y1 = int(math.floor((origin_y + height) / TILE_SIZE))
    mosaic = Image.new("RGB", (width, height), "#E8EEF4")
    fetched = 0
    for tile_x in range(tile_x0, tile_x1 + 1):
        for tile_y in range(tile_y0, tile_y1 + 1):
            tile = _fetch_tile(zoom, tile_x, tile_y, client)
            if tile is None:
                continue
            fetched += 1
            mosaic.paste(tile, (int(tile_x * TILE_SIZE - origin_x), int(tile_y * TILE_SIZE - origin_y)))
    if fetched == 0:
        return None
    return mosaic, zoom, origin_x, origin_y


def _project_world(lon: float, lat: float, zoom: int, origin_x: float, origin_y: float) -> tuple[int, int]:
    x, y = _lonlat_to_world(lon, lat, zoom)
    return int(x - origin_x), int(y - origin_y)


def _bbox(points: Sequence[tuple[float, float]], pad_ratio: float = 0.18) -> tuple[float, float, float, float]:
    lons = [p[0] for p in points]
    lats = [p[1] for p in points]
    min_lon, max_lon = min(lons), max(lons)
    min_lat, max_lat = min(lats), max(lats)
    lon_pad = max((max_lon - min_lon) * pad_ratio, 0.02)
    lat_pad = max((max_lat - min_lat) * pad_ratio, 0.02)
    return (min_lon - lon_pad, min_lat - lat_pad, max_lon + lon_pad, max_lat + lat_pad)


def _project_bbox(
    lon: float,
    lat: float,
    bbox: tuple[float, float, float, float],
    size: tuple[int, int],
) -> tuple[int, int]:
    min_lon, min_lat, max_lon, max_lat = bbox
    width, height = size
    pad = 36
    x = pad + (lon - min_lon) / max(max_lon - min_lon, 1e-6) * (width - 2 * pad)
    y = pad + (max_lat - lat) / max(max_lat - min_lat, 1e-6) * (height - 2 * pad)
    return int(x), int(y)


def _draw_pins_and_path(
    image: Image.Image,
    stops: Sequence[Mapping[str, Any]],
    path_points: Sequence[tuple[float, float]],
    projector,
    callout: str | None,
    title: str,
) -> Image.Image:
    draw = ImageDraw.Draw(image)
    width, height = image.size
    draw.rectangle((0, 0, width, 32), fill="#1B365D")
    draw.text((12, 8), title[:90], fill="white", font=_font(14))

    if len(path_points) >= 2:
        pixels = [projector(lon, lat) for lon, lat in path_points]
        draw.line(pixels, fill="#2E75B6", width=4)
    elif len(stops) >= 2:
        pixels = [projector(float(s["lon"]), float(s["lat"])) for s in stops]
        draw.line(pixels, fill="#2E75B6", width=4)

    placed: list[tuple[int, int]] = []
    for stop in stops:
        x, y = projector(float(stop["lon"]), float(stop["lat"]))
        # Nudge stacked park-once / optional pins so every number stays readable.
        while any(abs(x - px) < 18 and abs(y - py) < 18 for px, py in placed):
            x += 16
            y -= 12
        placed.append((x, y))
        optional = bool(stop.get("optional"))
        radius = 13
        if optional:
            # Dashed-looking optional pin: open circle with a broken outline.
            draw.ellipse((x - radius, y - radius, x + radius, y + radius), outline="#7F8C8D", width=2)
            draw.arc((x - radius - 2, y - radius - 2, x + radius + 2, y + radius + 2), 20, 70, fill="#7F8C8D", width=2)
            draw.arc((x - radius - 2, y - radius - 2, x + radius + 2, y + radius + 2), 110, 160, fill="#7F8C8D", width=2)
            draw.arc((x - radius - 2, y - radius - 2, x + radius + 2, y + radius + 2), 200, 250, fill="#7F8C8D", width=2)
            draw.arc((x - radius - 2, y - radius - 2, x + radius + 2, y + radius + 2), 290, 340, fill="#7F8C8D", width=2)
            label_fill = "#1B365D"
        else:
            draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill="#C0392B", outline="#7B241C", width=2)
            label_fill = "white"
        label = str(stop["number"])
        draw.text((x - (4 if len(label) == 1 else 7), y - 7), label, fill=label_fill, font=_font(12))

    footer_top = height - 48 if callout else height - 28
    draw.text((12, footer_top - 16), "Solid pins = locked stops. Dashed pins = OPTIONAL.", fill="#1B365D", font=_font(11))
    if callout:
        draw.rectangle((12, height - 48, width - 12, height - 12), fill="#FCE4D6", outline="#C65911")
        draw.text((20, height - 38), callout[:110], fill="#1B365D", font=_font(11))
    return image


def render_route_map(
    day: Mapping[str, Any],
    path: str | Path,
    *,
    extra_pins: Mapping[str, str] | None = None,
    allow_network: bool = False,
    client: httpx.Client | None = None,
) -> Path:
    """Write an annotated PNG. OSM tiles + OSRM geometry when allowed; else a schematic."""
    stops = day_map_stops(day, extra_pins)
    plotted, callout = city_cluster(stops)
    plot_stops = plotted or stops
    path_points: list[tuple[float, float]] = []
    source = "schematic from verified coordinates"
    owned_client = None
    active_client = client
    if allow_network and active_client is None:
        owned_client = httpx.Client(timeout=8.0, headers={"User-Agent": USER_AGENT})
        active_client = owned_client
    try:
        if allow_network and len(plot_stops) >= 2 and active_client is not None:
            geometry = fetch_osrm_geometry(
                [(float(s["lon"]), float(s["lat"])) for s in plot_stops],
                client=active_client,
            )
            if geometry:
                path_points = geometry
                source = "OSRM geometry"
        width, height = 720, 480
        basemap = None
        if allow_network and active_client is not None and plot_stops:
            points = [(float(s["lon"]), float(s["lat"])) for s in plot_stops]
            if path_points:
                points = points + path_points[:: max(1, len(path_points) // 40)]
            basemap = _osm_basemap(points, (width, height), active_client)
        if basemap:
            image, zoom, origin_x, origin_y = basemap
            source = f"OSM tiles + {source}" if path_points else "OSM tiles + straight legs"

            def projector(lon: float, lat: float, _zoom=zoom, _ox=origin_x, _oy=origin_y) -> tuple[int, int]:
                return _project_world(lon, lat, _zoom, _ox, _oy)

        else:
            image = Image.new("RGB", (width, height), "#F4F1EA")
            bbox_points = [(float(s["lon"]), float(s["lat"])) for s in plot_stops] or [(0.0, 0.0), (1.0, 1.0)]
            if path_points:
                bbox_points.extend(path_points)
            bbox = _bbox(bbox_points)

            def projector(lon: float, lat: float, _bbox=bbox, _size=(width, height)) -> tuple[int, int]:
                return _project_bbox(lon, lat, _bbox, _size)

        title = f"{day.get('label', 'Day')} · {source}"
        image = _draw_pins_and_path(image, plot_stops, path_points, projector, callout, title)
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        image.save(out, format="PNG")
        return out
    finally:
        if owned_client is not None:
            owned_client.close()


def write_day_maps(
    trip: Mapping[str, Any],
    out_dir: str | Path,
    *,
    allow_network: bool = False,
) -> list[Path]:
    extra_pins = trip.get("district_pins") or {}
    written: list[Path] = []
    root = Path(out_dir)
    for day in trip.get("days") or []:
        day_id = str(day.get("id") or day.get("short") or "day")
        written.append(
            render_route_map(
                day,
                root / f"{day_id}.png",
                extra_pins=extra_pins,
                allow_network=allow_network,
            )
        )
    return written
