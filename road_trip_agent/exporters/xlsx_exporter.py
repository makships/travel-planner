"""Formula-driven 5-tab workbook matching the canonical trip packet."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.page import PageMargins

from road_trip_agent.costs import summarize_costs
from road_trip_agent.maps import day_map_stops, write_day_maps
from road_trip_agent.routing import build_single_stop_url, day_route_url, stop_pin
from road_trip_agent.timing import departure_hour_from_label, estimate_drive_range, leave_by_cutoff
from road_trip_agent.trip import party_size

NAVY = "1B365D"
SECTION = "2E75B6"
YELLOW = "FFF2CC"
GREEN = "C6EFCE"
CEILING = "FCE4D6"
DRIVE = "F4B183"
WALK = "DDEBF7"
WHITE = "FFFFFF"
OPTIONAL = "E8DAEF"
COMPACT_ROW_HEIGHT = 28  # ~37 px; keep every activity row in the 34–40 px band
THIN = Border(
    left=Side(style="thin", color="BFBFBF"),
    right=Side(style="thin", color="BFBFBF"),
    top=Side(style="thin", color="BFBFBF"),
    bottom=Side(style="thin", color="BFBFBF"),
)
DAY_FILLS = ("D6EAF8", "D5F5E3", "FDEBD0", "E8DAEF", "D6DBDF")


def _fill(hex_color: str) -> PatternFill:
    return PatternFill("solid", fgColor=hex_color)


def _font(bold: bool = False, color: str = "000000", size: int = 11) -> Font:
    return Font(name="Calibri", bold=bold, color=color, size=size)


def _apply_header_footer(ws, title: str) -> None:
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.page_setup.paperSize = ws.PAPERSIZE_TABLOID
    ws.page_margins = PageMargins(left=0.4, right=0.4, top=0.6, bottom=0.5)
    ws.oddHeader.left.text = title
    ws.oddFooter.right.text = "Page &P of &N"
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.freeze_panes = "A3"
    ws.sheet_view.showGridLines = False
    ws.print_title_rows = "1:2"
    ws.page_setup.horizontalCentered = True


def _set_widths(ws, widths: dict[str, float]) -> None:
    for col, width in widths.items():
        ws.column_dimensions[col].width = width


def _write(ws, row: int, col: int, value, fill=None, font=None, fmt=None, align=None, border=True):
    cell = ws.cell(row, col, value)
    if fill:
        cell.fill = fill
    if font:
        cell.font = font
    if fmt:
        cell.number_format = fmt
    cell.alignment = align or Alignment(vertical="center", wrap_text=True)
    if border:
        cell.border = THIN
    return cell


def _merge_title(ws, row: int, last_col: int, text: str, fill_hex: str, size: int = 14) -> None:
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=last_col)
    cell = ws.cell(row, 1, text)
    cell.fill = _fill(fill_hex)
    cell.font = _font(True, "FFFFFF", size)
    cell.alignment = Alignment(vertical="center", wrap_text=True)
    for col in range(1, last_col + 1):
        ws.cell(row, col).fill = _fill(fill_hex)
        ws.cell(row, col).border = THIN
    ws.row_dimensions[row].height = 22


def _section(ws, row: int, last_col: int, text: str) -> None:
    _merge_title(ws, row, last_col, text, SECTION, 12)


def _minutes(label: str) -> int:
    text = str(label).strip().upper().replace(".", "")
    if "AM" in text or "PM" in text:
        clock, meridiem = text.replace("AM", " AM").replace("PM", " PM").split()
        hour, minute = clock.split(":") if ":" in clock else (clock, "00")
        hour_i = int(hour) % 12
        if meridiem == "PM":
            hour_i += 12
        return hour_i * 60 + int(minute)
    hour, minute = text.split(":")
    return int(hour) * 60 + int(minute)


def _slot_labels(start: str = "08:00", end: str = "22:00") -> list[str]:
    start_m = _minutes(start)
    end_m = _minutes(end)
    labels = []
    current = start_m
    while current < end_m:
        hour, minute = divmod(current, 60)
        suffix = "AM" if hour < 12 else "PM"
        display_hour = hour % 12 or 12
        labels.append(f"{display_hour}:{minute:02d} {suffix}")
        current += 30
    return labels


def _overlaps(slot_start: int, window_start: int, window_end: int) -> bool:
    slot_end = slot_start + 30
    return slot_start < window_end and slot_end > window_start


def short_tag(stop: Mapping[str, Any]) -> str:
    """Compact bar label so letters never stack inside a 30-minute column."""
    if stop.get("tag"):
        return str(stop["tag"])
    name = str(stop.get("name", "")).lower()
    kind = str(stop.get("kind", "")).lower()
    if stop.get("optional"):
        return "OPT"
    if kind == "drive" or name.startswith("drive"):
        return "Drive"
    if "harry potter" in name:
        return "HP"
    if "starbucks" in name or "roast" in name:
        return "Roast"
    if "360" in name:
        return "360"
    if "jumu" in name:
        return "Jumu'ah"
    if "lunch" in name or (kind == "meal" and "dinner" not in name):
        return "Lunch"
    if "dinner" in name:
        return "Dinner"
    if kind == "lodging" or "hotel" in name:
        return "Hotel"
    if kind == "prayer":
        return "Prayer"
    if "balloon" in name:
        return "Balloon"
    if "garfield" in name:
        return "Garden"
    if "bean" in name:
        return "Bean"
    if "flyover" in name or "navy pier" in name:
        return "Pier"
    if "wonderfest" in name:
        return "Fest"
    words = str(stop.get("name", "Stop")).replace("—", " ").split()
    return (words[0] if words else "Stop")[:8]


def _hover_note(cell, text: str) -> None:
    """Excel hover Note (legacy comment), not a threaded Comment."""
    cleaned = str(text or "").strip()
    if not cleaned:
        return
    note = Comment(cleaned, "Road Trip Agent")
    note.width = 280
    note.height = 90
    cell.comment = note


def _drive_range_text(stop: Mapping[str, Any], *, holiday: bool = False, weekend: bool = False) -> str:
    if stop.get("leg_range"):
        source = stop.get("range_source") or "free-flow OSRM plus buffer"
        return f"{stop['leg_range']} ({source})"
    start = stop.get("start") or ""
    end = stop.get("end") or ""
    if not start or not end:
        return ""
    duration = max(1, _minutes(end) - _minutes(start))
    hour = departure_hour_from_label(stop.get("time") or start)
    estimated = estimate_drive_range(duration, hour, holiday=holiday, weekend=weekend)
    return estimated["display"]


def export_xlsx(
    trip: Mapping[str, Any],
    path: str | Path,
    *,
    allow_network: bool = False,
) -> Path:
    wb = Workbook()
    wb.calculation.calcMode = "auto"
    wb.calculation.fullCalcOnLoad = True

    budget = wb.active
    budget.title = "Final Budget & Checklist"
    gantt = wb.create_sheet("Itinerary Gantt")
    booking = wb.create_sheet("Booking Quick List")
    drive = wb.create_sheet("Drive & GPS Stops")
    maps_ws = wb.create_sheet("Route Maps")

    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    map_dir = out.parent / "maps"
    map_paths = write_day_maps(trip, map_dir, allow_network=allow_network)

    price_cells = _build_gantt(gantt, trip)
    _build_budget(budget, trip)
    _build_booking(booking, trip, price_cells)
    _build_drive(drive, trip)
    _build_route_maps(maps_ws, trip, map_paths)

    # Visible tabs stay in canonical order. Archive drafts are hidden after Route Maps.
    for sheet in wb.worksheets:
        if sheet.title.startswith("[Archive]"):
            sheet.sheet_state = "hidden"

    wb.save(out)
    return out


def _build_budget(ws, trip: Mapping[str, Any]) -> None:
    meta = trip["trip"]
    costs = summarize_costs(trip)
    last_col = 7
    _apply_header_footer(ws, "Final Budget & Checklist")
    _set_widths(
        ws,
        {"A": 62, "B": 18, "C": 16, "D": 16, "E": 16, "F": 18, "G": 78},
    )
    _merge_title(
        ws,
        1,
        last_col,
        f"FINAL BUDGET & CHECKLIST · {meta.get('name', '')} · {meta.get('dates', '')}",
        NAVY,
        14,
    )
    _merge_title(
        ws,
        2,
        last_col,
        meta.get("locked_plan_line", "Locked plan · yellow cells are inputs · totals are formulas"),
        SECTION,
        10,
    )

    row = 4
    _section(ws, row, last_col, "1 · EXECUTIVE SUMMARY")
    summary = [
        ("Trip dates", meta.get("dates", "")),
        ("Party", meta.get("party_summary", "")),
        ("Hotel", trip["lodging"].get("summary", trip["lodging"].get("name", ""))),
        ("Vehicle", trip["vehicle"].get("summary", "")),
        ("Route", meta.get("route_summary", "")),
    ]
    for offset, (label, value) in enumerate(summary, start=1):
        _write(ws, row + offset, 1, label, _fill("D6EAF8"), _font(True))
        ws.merge_cells(start_row=row + offset, start_column=2, end_row=row + offset, end_column=last_col)
        _write(ws, row + offset, 2, value, _fill(WHITE))
        for col in range(3, last_col + 1):
            ws.cell(row + offset, col).border = THIN
            ws.cell(row + offset, col).fill = _fill(WHITE)
    total_row = row + 6
    _write(ws, total_row, 1, "Grand total (locked base)", _fill(GREEN), _font(True))
    # Filled after budget block is written; placeholder formula patched later.
    ws.merge_cells(start_row=total_row, start_column=2, end_row=total_row, end_column=last_col)

    # Fuel
    fuel_header = 12
    _section(ws, fuel_header, last_col, "2 · FUEL — state-by-state (yellow MPG input)")
    headers = ["Leg / state", "Miles", "MPG (input)", "$ / gal", "Gallons", "Fuel cost", "Basis"]
    for col, header in enumerate(headers, start=1):
        _write(ws, fuel_header + 1, col, header, _fill(NAVY), _font(True, "FFFFFF", 10))
    mpg_cell = "C14"
    first_fuel = 14
    for index, leg in enumerate(trip["fuel_legs"]):
        r = first_fuel + index
        _write(ws, r, 1, leg["name"])
        _write(ws, r, 2, float(leg["miles"]), fmt="0.0")
        if index == 0:
            _write(ws, r, 3, float(trip["vehicle"]["mpg"]), _fill(YELLOW), _font(True), "0.0")
        else:
            _write(ws, r, 3, f"=${mpg_cell}", _fill(YELLOW), fmt="0.0")
        _write(ws, r, 4, float(leg["price_per_gal"]), fmt="0.000")
        _write(ws, r, 5, f"=B{r}/C{r}", fmt="0.00")
        _write(ws, r, 6, f"=E{r}*D{r}", fmt='"$"#,##0.00')
        _write(ws, r, 7, leg.get("basis", ""))
    last_fuel = first_fuel + len(trip["fuel_legs"]) - 1
    fuel_total_row = last_fuel + 1
    _write(ws, fuel_total_row, 1, "FUEL TOTAL", _fill(GREEN), _font(True))
    _write(ws, fuel_total_row, 2, f"=SUM(B{first_fuel}:B{last_fuel})", _fill(GREEN), _font(True), "0.0")
    _write(ws, fuel_total_row, 3, "", _fill(GREEN))
    _write(ws, fuel_total_row, 4, "", _fill(GREEN))
    _write(ws, fuel_total_row, 5, f"=SUM(E{first_fuel}:E{last_fuel})", _fill(GREEN), _font(True), "0.00")
    _write(ws, fuel_total_row, 6, f"=SUM(F{first_fuel}:F{last_fuel})", _fill(GREEN), _font(True), '"$"#,##0.00')
    _write(ws, fuel_total_row, 7, "Miles ÷ MPG × state price. AAA Dec 23, 2026 regular: OH / IN / IL.", _fill(GREEN))
    note_row = fuel_total_row + 1
    ws.merge_cells(start_row=note_row, start_column=1, end_row=note_row, end_column=last_col)
    _write(
        ws,
        note_row,
        1,
        trip["vehicle"].get("fuel_note", "MPG is an assumption. Edit the yellow cells."),
        _fill(YELLOW),
        border=True,
    )

    # Tolls
    toll_header = note_row + 2
    _section(ws, toll_header, last_col, "3 · TOLLS — E-ZPass (primary)")
    toll_cols = ["Route / plaza", "E-ZPass / I-PASS", "Pay online / cash", "Crossings", "E-ZPass total", "Basis", ""]
    for col, header in enumerate(toll_cols, start=1):
        _write(ws, toll_header + 1, col, header, _fill(NAVY), _font(True, "FFFFFF", 10))
    toll_rows = trip["tolls"].get("rows") or []
    first_toll = toll_header + 2
    recommended_row = None
    ceiling_row = None
    for index, item in enumerate(toll_rows):
        r = first_toll + index
        fill = _fill(GREEN) if item.get("role") == "recommended" else (
            _fill(CEILING) if item.get("role") in {"ceiling", "difference"} else _fill(WHITE)
        )
        _write(ws, r, 1, item["name"], fill, _font(item.get("role") in {"recommended", "ceiling", "difference"}))
        _write(ws, r, 2, item.get("etc", ""), fill, fmt='"$"#,##0.00' if isinstance(item.get("etc"), (int, float)) else None)
        _write(ws, r, 3, item.get("cash", ""), fill, fmt='"$"#,##0.00' if isinstance(item.get("cash"), (int, float)) else None)
        _write(ws, r, 4, item.get("crossings", ""), fill)
        if item.get("role") == "ceiling_total":
            # sum the ceiling component rows marked include_in_ceiling
            parts = [
                first_toll + i
                for i, other in enumerate(toll_rows)
                if other.get("include_in_ceiling")
            ]
            formula = "+".join(f"E{p}" for p in parts) if parts else item.get("etc_total", 0)
            _write(ws, r, 5, f"={formula}" if parts else item.get("etc_total", 0), fill, _font(True), '"$"#,##0.00')
            ceiling_row = r
        elif item.get("role") == "difference":
            _write(ws, r, 5, f"=E{ceiling_row}-E{recommended_row}", fill, _font(True), '"$"#,##0.00')
        elif item.get("formula_total"):
            _write(ws, r, 5, item["formula_total"], fill, fmt='"$"#,##0.00')
        else:
            etc = item.get("etc")
            crossings = item.get("crossings")
            if isinstance(etc, (int, float)) and isinstance(crossings, (int, float)):
                _write(ws, r, 5, f"=B{r}*D{r}", fill, fmt='"$"#,##0.00')
            else:
                _write(ws, r, 5, item.get("etc_total", ""), fill, fmt='"$"#,##0.00')
        _write(ws, r, 6, item.get("basis", ""), fill)
        _write(ws, r, 7, "", fill)
        if item.get("role") == "recommended":
            recommended_row = r
            # recommended total is the locked toll input
            ws.cell(r, 5, f"=B{r}" if isinstance(item.get("etc"), (int, float)) else item.get("etc_total"))
            ws.cell(r, 5).number_format = '"$"#,##0.00'
            ws.cell(r, 5).fill = fill
            ws.cell(r, 5).font = _font(True)
    last_toll = first_toll + len(toll_rows) - 1

    # Budget
    bud_header = last_toll + 2
    _section(ws, bud_header, last_col, "4 · FULL TRIP BUDGET")
    bud_cols = ["Category", "Party 1", "Party 2", "All $ total", "Notes / basis", "", ""]
    for col, header in enumerate(bud_cols, start=1):
        _write(ws, bud_header + 1, col, header, _fill(NAVY), _font(True, "FFFFFF", 10))

    n_parties = len(trip["parties"])
    lodging_total = costs["budget"]["lodging"]
    parking = costs["budget"]["parking"]
    food = costs["budget"]["food"]
    heads = costs["budget"]["headcounts"]
    people = sum(heads)

    categories = []
    # We'll write formulas that reference fuel total and recommended toll cells.
    r = bud_header + 2
    # Lodging
    lodging_splits = trip["lodging"].get("party_split") or [lodging_total / n_parties] * n_parties
    _write(ws, r, 1, trip["lodging"].get("budget_label", "Lodging"))
    _write(ws, r, 2, float(lodging_splits[0]), fmt='"$"#,##0.00')
    _write(ws, r, 3, float(lodging_splits[1]) if n_parties > 1 else 0, fmt='"$"#,##0.00')
    _write(ws, r, 4, f"=B{r}+C{r}", fmt='"$"#,##0.00')
    _write(ws, r, 5, trip["lodging"].get("budget_note", ""))
    lodging_row = r

    r += 1
    ticket_splits = costs["attractions"]["portal_party"]
    _write(ws, r, 1, "Attractions (locked portal prices)")
    _write(ws, r, 2, float(ticket_splits[0]), fmt='"$"#,##0.00')
    _write(ws, r, 3, float(ticket_splits[1]) if n_parties > 1 else 0, fmt='"$"#,##0.00')
    _write(ws, r, 4, f"=B{r}+C{r}", fmt='"$"#,##0.00')
    _write(ws, r, 5, "Exact age-bracket portal totals. See Booking Quick List.")
    tickets_row = r

    r += 1
    _write(ws, r, 1, "Parking (shared 50/50)")
    _write(ws, r, 4, parking, fmt='"$"#,##0.00')
    _write(ws, r, 2, f"=D{r}/2", fmt='"$"#,##0.00')
    _write(ws, r, 3, f"=D{r}-B{r}", fmt='"$"#,##0.00')
    _write(ws, r, 5, trip.get("parking_note", "Shared parking."))
    parking_row = r

    r += 1
    _write(ws, r, 1, "Fuel (shared 50/50)")
    _write(ws, r, 4, f"=F{fuel_total_row}", fmt='"$"#,##0.00')
    _write(ws, r, 2, f"=D{r}/2", fmt='"$"#,##0.00')
    _write(ws, r, 3, f"=D{r}-B{r}", fmt='"$"#,##0.00')
    _write(ws, r, 5, "From the fuel total. Recalculates if the yellow MPG changes.")
    fuel_budget_row = r

    r += 1
    _write(ws, r, 1, "Tolls — recommended route (shared 50/50)")
    _write(ws, r, 4, f"=E{recommended_row}", fmt='"$"#,##0.00')
    _write(ws, r, 2, f"=D{r}/2", fmt='"$"#,##0.00')
    _write(ws, r, 3, f"=D{r}-B{r}", fmt='"$"#,##0.00')
    _write(ws, r, 5, "E-ZPass / I-PASS recommended route. Ceiling lives below.")
    toll_budget_row = r

    r += 1
    _write(ws, r, 1, "Food estimate (headcount split)")
    _write(ws, r, 4, food, fmt='"$"#,##0.00')
    _write(ws, r, 2, f"=D{r}*{heads[0]}/{people}", fmt='"$"#,##0.00')
    _write(ws, r, 3, f"=D{r}-B{r}", fmt='"$"#,##0.00')
    _write(ws, r, 5, trip.get("food", {}).get("note", "Headcount-weighted food estimate."))
    food_row = r

    r += 1
    _write(ws, r, 1, "Subtotal (before ceiling items)", _fill(GREEN), _font(True))
    _write(ws, r, 2, f"=B{lodging_row}+B{tickets_row}+B{parking_row}+B{fuel_budget_row}+B{toll_budget_row}+B{food_row}", _fill(GREEN), _font(True), '"$"#,##0.00')
    _write(ws, r, 3, f"=C{lodging_row}+C{tickets_row}+C{parking_row}+C{fuel_budget_row}+C{toll_budget_row}+C{food_row}", _fill(GREEN), _font(True), '"$"#,##0.00')
    _write(ws, r, 4, f"=D{lodging_row}+D{tickets_row}+D{parking_row}+D{fuel_budget_row}+D{toll_budget_row}+D{food_row}", _fill(GREEN), _font(True), '"$"#,##0.00')
    _write(ws, r, 5, "Lodging + locked attractions + parking + fuel + recommended tolls + food.", _fill(GREEN))
    subtotal_row = r

    r += 1
    _write(ws, r, 1, "GRAND TOTAL (LOCKED BASE)", _fill(GREEN), _font(True))
    _write(ws, r, 2, f"=B{subtotal_row}", _fill(GREEN), _font(True), '"$"#,##0.00')
    _write(ws, r, 3, f"=C{subtotal_row}", _fill(GREEN), _font(True), '"$"#,##0.00')
    _write(ws, r, 4, f"=D{subtotal_row}", _fill(GREEN), _font(True), '"$"#,##0.00')
    _write(ws, r, 5, "Locked base. Ceiling adds are optional and listed next.", _fill(GREEN))
    locked_row = r

    # Patch executive summary grand total
    ws.cell(total_row, 2, f"=D{locked_row}")
    ws.cell(total_row, 2).number_format = '"$"#,##0.00'
    ws.cell(total_row, 2).fill = _fill(GREEN)
    ws.cell(total_row, 2).font = _font(True)
    for col in range(2, last_col + 1):
        ws.cell(total_row, col).fill = _fill(GREEN)
        ws.cell(total_row, col).border = THIN

    r += 2
    _section(ws, r, last_col, "5 · ALL-IN MAX CEILING ADDS")
    r += 1
    for col, header in enumerate(["Ceiling add", "Party 1", "Party 2", "All $ total", "Notes / basis", "", ""], start=1):
        _write(ws, r, col, header, _fill(NAVY), _font(True, "FFFFFF", 10))
    first_ceil = r + 1
    for index, item in enumerate(trip.get("ceiling_adds") or []):
        rr = first_ceil + index
        splits = item.get("party") or [float(item["all"]) / 2, float(item["all"]) / 2]
        _write(ws, rr, 1, item["name"], _fill(CEILING))
        _write(ws, rr, 2, float(splits[0]), _fill(CEILING), fmt='"$"#,##0.00')
        _write(ws, rr, 3, float(splits[1]), _fill(CEILING), fmt='"$"#,##0.00')
        _write(ws, rr, 4, f"=B{rr}+C{rr}", _fill(CEILING), fmt='"$"#,##0.00')
        _write(ws, rr, 5, item.get("note", ""), _fill(CEILING))
    last_ceil = first_ceil + len(trip.get("ceiling_adds") or []) - 1
    ceil_total = last_ceil + 1
    _write(ws, ceil_total, 1, "ALL-IN MAX CEILING", _fill(CEILING), _font(True))
    _write(ws, ceil_total, 2, f"=B{locked_row}+SUM(B{first_ceil}:B{last_ceil})", _fill(CEILING), _font(True), '"$"#,##0.00')
    _write(ws, ceil_total, 3, f"=C{locked_row}+SUM(C{first_ceil}:C{last_ceil})", _fill(CEILING), _font(True), '"$"#,##0.00')
    _write(ws, ceil_total, 4, f"=D{locked_row}+SUM(D{first_ceil}:D{last_ceil})", _fill(CEILING), _font(True), '"$"#,##0.00')
    _write(ws, ceil_total, 5, "Locked base + ceiling adds.", _fill(CEILING))

    # Ticket links
    tix_header = ceil_total + 2
    _section(ws, tix_header, last_col, "6 · TICKET LINKS & PARKING GARAGE ADDRESSES")
    tix_cols = ["Attraction / stop", "Lowest-price ticket link", "Price basis (All N)", "Deadline / note", "Parking address · clearance · price · walk", "", ""]
    for col, header in enumerate(tix_cols, start=1):
        _write(ws, tix_header + 1, col, header, _fill(NAVY), _font(True, "FFFFFF", 10))
    tix_row = tix_header + 2
    for item in trip.get("ticket_links") or trip["attractions"]:
        _write(ws, tix_row, 1, item.get("name"))
        url = item.get("portal_url") or item.get("official_url") or ""
        cell = _write(ws, tix_row, 2, item.get("book_through") or url)
        if url:
            cell.hyperlink = url
            cell.font = Font(name="Calibri", color="0563C1", underline="single")
        price = item.get("price_basis")
        if price is None and item.get("portal_all") is not None:
            price = float(item["portal_all"])
        _write(ws, tix_row, 3, price if price is not None else item.get("price_label", ""), fmt='"$"#,##0.00' if isinstance(price, (int, float)) else None)
        _write(ws, tix_row, 4, item.get("deadline_note") or item.get("note", ""))
        _write(ws, tix_row, 5, item.get("parking_text") or item.get("parking_address", ""))
        tix_row += 1

    tips_header = tix_row + 1
    _section(ws, tips_header, last_col, "7 · FUEL & TICKET TIPS (AAA membership & booking tips)")
    tip_row = tips_header + 1
    for tip in trip.get("tips") or []:
        _write(ws, tip_row, 1, tip.get("name", ""), font=_font(True))
        url = tip.get("url", "")
        cell = _write(ws, tip_row, 2, tip.get("label") or url)
        if url:
            cell.hyperlink = url
            cell.font = Font(name="Calibri", color="0563C1", underline="single")
        ws.merge_cells(start_row=tip_row, start_column=3, end_row=tip_row, end_column=last_col)
        _write(ws, tip_row, 3, tip.get("note", ""))
        tip_row += 1

    check_header = tip_row + 1
    _section(ws, check_header, last_col, "8 · PRE-TRIP CALL & BUY CHECKLIST")
    for col, header in enumerate(["Done", "Task", "When", "Who", "", "", ""], start=1):
        _write(ws, check_header + 1, col, header, _fill(NAVY), _font(True, "FFFFFF", 10))
    first_check = check_header + 2
    for index, item in enumerate(trip.get("checklist") or []):
        rr = first_check + index
        _write(ws, rr, 1, "☐", align=Alignment(horizontal="center", vertical="center"))
        _write(ws, rr, 2, item["task"])
        _write(ws, rr, 3, item["when"])
        _write(ws, rr, 4, item["who"])
        ws.merge_cells(start_row=rr, start_column=2, end_row=rr, end_column=2)
    last_check = first_check + max(len(trip.get("checklist") or []), 1) - 1
    dv = DataValidation(type="list", formula1='"☐,☑"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"A{first_check}:A{last_check}")

    ws.auto_filter.ref = None
    ws.oddHeader.center.text = meta.get("name", "")
    ws.row_dimensions[1].height = 24
    _ = party_size  # party size is encoded in the summary line


def _build_gantt(ws, trip: Mapping[str, Any]) -> dict[str, str]:
    meta = trip["trip"]
    extra_pins = trip.get("district_pins") or {}
    avoid = bool(meta.get("avoid_tolls", True))
    slots = _slot_labels(trip.get("gantt", {}).get("start", "08:00"), trip.get("gantt", {}).get("end", "22:00"))
    slot_col0 = 6
    notes_col = slot_col0 + len(slots)
    last_col = notes_col
    _apply_header_footer(ws, "Itinerary Gantt")
    ws.freeze_panes = "F4"
    _merge_title(
        ws,
        1,
        last_col,
        f"ITINERARY GANTT · {meta.get('name', '')} · {meta.get('dates', '')}",
        NAVY,
        14,
    )
    _merge_title(
        ws,
        2,
        last_col,
        "30-min grid · orange = Drive + Park (full day height) · light blue = walk buffer · hover an Activity cell for the full note · short tags sit inside the bars",
        SECTION,
        10,
    )
    headers = ["Day", "Time", "Activity", "Site", "Map"] + slots + ["Notes"]
    for col, header in enumerate(headers, start=1):
        _write(ws, 3, col, header, _fill(NAVY), _font(True, "FFFFFF", 9), align=Alignment(horizontal="center", vertical="center", wrap_text=True))
    ws.column_dimensions["A"].width = 16
    ws.column_dimensions["B"].width = 16
    ws.column_dimensions["C"].width = 42
    ws.column_dimensions["D"].width = 10
    ws.column_dimensions["E"].width = 10
    for col in range(slot_col0, slot_col0 + len(slots)):
        ws.column_dimensions[get_column_letter(col)].width = 7.4
    ws.column_dimensions[get_column_letter(notes_col)].width = 36
    ws.row_dimensions[3].height = 30
    ws.auto_filter.ref = f"A3:{get_column_letter(notes_col)}3"

    slot_starts = [_minutes(label) for label in slots]
    row = 4
    price_cells: dict[str, str] = {}
    holiday_trip = "christmas" in str(meta.get("dates", "")).lower() or "holiday" in str(meta.get("dates", "")).lower()

    for day_index, day in enumerate(trip["days"]):
        day_fill = _fill(DAY_FILLS[day_index % len(DAY_FILLS)])
        activity_stops = [stop for stop in day["stops"] if stop.get("kind") != "drive"]
        drive_stops = [stop for stop in day["stops"] if stop.get("kind") == "drive"]
        if not activity_stops:
            activity_stops = list(day["stops"])
        optional_names = [stop.get("name", "optional stop") for stop in day["stops"] if stop.get("optional")]
        block_start = row
        drive_windows = []
        for stop in drive_stops:
            start = _minutes(stop.get("start") or stop.get("time") or "08:00")
            end = _minutes(stop.get("end") or stop.get("time") or "08:30")
            if end <= start:
                end = start + 30
            drive_windows.append((start, end, stop))

        last_activity_row = None
        for stop in activity_stops:
            row_fill = _fill(OPTIONAL) if stop.get("optional") else day_fill
            _write(ws, row, 1, day.get("short") or day["label"], row_fill, _font(True, size=9))
            _write(ws, row, 2, stop.get("time", ""), row_fill, _font(size=9))
            activity_cell = _write(ws, row, 3, stop.get("name", ""), row_fill, _font(size=9))
            full_note = stop.get("note") or ""
            if stop.get("hours_note"):
                full_note = f"{full_note} {stop['hours_note']}".strip()
            leave_by = stop.get("leave_by")
            if not leave_by and stop.get("timed_slot"):
                inbound = _inbound_leg_range(day, stop)
                high = None
                if "typically" in inbound:
                    try:
                        high = int(inbound.split("typically", 1)[1].split("min", 1)[0].split("-")[-1].strip())
                    except ValueError:
                        high = None
                if high:
                    leave_by = leave_by_cutoff(str(stop["timed_slot"]), high)["leave_by"]
            if leave_by:
                full_note = f"{full_note} Leave by {leave_by} (upper bound of the scheduled drive range).".strip()
            _hover_note(activity_cell, f"{stop.get('name', '')}. {full_note}".strip())

            site_url = stop.get("official_url") or ""
            site_cell = _write(ws, row, 4, "Site" if site_url else "", row_fill, _font(size=9), align=Alignment(horizontal="center", vertical="center"))
            if site_url:
                site_cell.hyperlink = site_url
                site_cell.font = Font(name="Calibri", color="0563C1", underline="single", size=9)

            try:
                pin = stop_pin(stop, extra_pins)
                map_url = build_single_stop_url(pin, avoid_tolls=avoid and bool(stop.get("avoid_tolls", True)))
            except ValueError:
                pin = ""
                map_url = ""
            map_cell = _write(ws, row, 5, "Map" if map_url else "", row_fill, _font(size=9), align=Alignment(horizontal="center", vertical="center"))
            if map_url:
                map_cell.hyperlink = map_url
                map_cell.font = Font(name="Calibri", color="0563C1", underline="single", size=9)
                _hover_note(map_cell, pin)

            start = _minutes(stop.get("start") or _first_clock(stop.get("time", "08:00")))
            end = _minutes(stop.get("end") or _first_clock(stop.get("time", "08:30")))
            if end <= start:
                end = start + 30
            kind = str(stop.get("kind", "activity")).lower()
            bar_fill = _fill(WALK) if kind == "walk" else row_fill
            tag = short_tag(stop)
            tagged = False
            for offset, slot_start in enumerate(slot_starts):
                cell = ws.cell(row, slot_col0 + offset, "")
                cell.border = THIN
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=False)
                cell.font = _font(True, size=7)
                in_drive = any(_overlaps(slot_start, dw[0], dw[1]) for dw in drive_windows)
                if in_drive:
                    cell.fill = _fill(DRIVE)
                elif _overlaps(slot_start, start, end):
                    cell.fill = bar_fill
                    if not tagged:
                        cell.value = tag
                        _hover_note(cell, f"{stop.get('name', '')}. {full_note}".strip())
                        tagged = True
                else:
                    cell.fill = _fill(WHITE)
            summary = "OPTIONAL — not in locked totals" if stop.get("optional") else (stop.get("note", "")[:80])
            _write(ws, row, notes_col, summary, row_fill, _font(size=8))
            ws.row_dimensions[row].height = COMPACT_ROW_HEIGHT
            last_activity_row = row
            row += 1

        if optional_names and last_activity_row:
            evening_row = last_activity_row
            for candidate in range(block_start, last_activity_row + 1):
                name = str(ws.cell(candidate, 3).value or "")
                if not name.upper().startswith("OPTIONAL"):
                    evening_row = candidate
            evening = ws.cell(evening_row, notes_col)
            extra = " Evening optional: " + "; ".join(optional_names) + " (excluded from locked budget)."
            evening.value = f"{evening.value or ''}{extra}".strip()
            activity_cell = ws.cell(evening_row, 3)
            prior = activity_cell.comment.text if activity_cell.comment else str(activity_cell.value or "")
            _hover_note(activity_cell, f"{prior}{extra}")

        # Paint drive bands on every row of the day block, including any spacer.
        block_end = row - 1
        drive_tagged = set()
        for r in range(block_start, block_end + 1):
            for offset, slot_start in enumerate(slot_starts):
                matching = [dw for dw in drive_windows if _overlaps(slot_start, dw[0], dw[1])]
                if matching:
                    cell = ws.cell(r, slot_col0 + offset)
                    cell.fill = _fill(DRIVE)
                    cell.border = THIN
                    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=False)
                    if r == block_start and matching[0][0] not in drive_tagged:
                        cell.value = "Drive"
                        cell.font = _font(True, size=7)
                        drive_stop = matching[0][2]
                        range_text = _drive_range_text(
                            drive_stop,
                            holiday=holiday_trip or "christmas" in str(day.get("label", "")).lower(),
                            weekend=str(day.get("short", "")).lower().startswith(("sat", "sun")),
                        )
                        _hover_note(cell, f"{drive_stop.get('name', 'Drive')}. {range_text} {drive_stop.get('note', '')}".strip())
                        drive_tagged.add(matching[0][0])
            ws.row_dimensions[r].height = COMPACT_ROW_HEIGHT
        row += 1  # spacer between days

    # ROI table
    row += 1
    _section(ws, row, min(8, last_col), "ATTRACTION COST · PLANNED HOURS · ROI ($/hr)")
    row += 1
    roi_headers = ["Attraction", "Ticket $ (portal)", "Parking $", "Total $", "Planned hours", "ROI $/hr", "Notes", "Attraction id"]
    for col, header in enumerate(roi_headers, start=1):
        _write(ws, row, col, header, _fill(NAVY), _font(True, "FFFFFF", 10))
    row += 1
    first_roi = row
    paid = [item for item in trip["attractions"] if item.get("paid", True) and not item.get("optional")]
    for item in paid:
        _write(ws, row, 1, item["name"])
        _write(ws, row, 2, float(item["portal_all"]), fmt='"$"#,##0.00')
        _write(ws, row, 3, float(item.get("parking_allocated", 0.0)), fmt='"$"#,##0.00')
        _write(ws, row, 4, f"=B{row}+C{row}", fmt='"$"#,##0.00')
        _write(ws, row, 5, float(item["planned_hours"]), fmt="0.00")
        _write(ws, row, 6, f"=IF(E{row}=0,\"\",D{row}/E{row})", fmt='"$"#,##0.00')
        _write(ws, row, 7, item.get("roi_note", "Portal ticket + allocated parking"))
        _write(ws, row, 8, item["id"])
        price_cells[item["id"]] = f"='Itinerary Gantt'!B{row}"
        row += 1
    last_roi = row - 1
    _write(ws, row, 1, "PAID ATTRACTIONS TOTAL", _fill(GREEN), _font(True))
    _write(ws, row, 2, f"=SUM(B{first_roi}:B{last_roi})", _fill(GREEN), _font(True), '"$"#,##0.00')
    _write(ws, row, 3, f"=SUM(C{first_roi}:C{last_roi})", _fill(GREEN), _font(True), '"$"#,##0.00')
    _write(ws, row, 4, f"=SUM(D{first_roi}:D{last_roi})", _fill(GREEN), _font(True), '"$"#,##0.00')
    _write(ws, row, 5, f"=SUM(E{first_roi}:E{last_roi})", _fill(GREEN), _font(True), "0.00")
    _write(ws, row, 6, f"=IF(E{row}=0,\"\",B{row}/E{row})", _fill(GREEN), _font(True), '"$"#,##0.00')
    _write(ws, row, 7, "Ticket-only average $/hr. Optional rows are excluded.", _fill(GREEN))
    ticket_roi_row = row
    row += 1
    _write(ws, row, 1, "WITH PARKING", _fill(GREEN), _font(True))
    _write(ws, row, 2, f"=B{ticket_roi_row}", _fill(GREEN), fmt='"$"#,##0.00')
    _write(ws, row, 3, f"=C{ticket_roi_row}", _fill(GREEN), fmt='"$"#,##0.00')
    _write(ws, row, 4, f"=D{ticket_roi_row}", _fill(GREEN), fmt='"$"#,##0.00')
    _write(ws, row, 5, f"=E{ticket_roi_row}", _fill(GREEN), fmt="0.00")
    _write(ws, row, 6, f"=IF(E{row}=0,\"\",D{row}/E{row})", _fill(GREEN), _font(True), '"$"#,##0.00')
    _write(ws, row, 7, "Ticket + parking average $/hr", _fill(GREEN))

    # Legend
    row += 2
    _write(ws, row, 1, "Legend", font=_font(True))
    _write(ws, row, 2, "Drive + Park", _fill(DRIVE))
    _write(ws, row, 3, "Walk buffer", _fill(WALK))
    _write(ws, row, 4, "Optional", _fill(OPTIONAL))
    return price_cells


def _first_clock(value: str) -> str:
    text = str(value)
    for token in text.replace("–", "-").replace("—", "-").split("-"):
        token = token.strip()
        if token:
            return token
    return "08:00"


def _build_booking(ws, trip: Mapping[str, Any], price_cells: dict[str, str]) -> None:
    meta = trip["trip"]
    n = party_size(trip)
    _apply_header_footer(ws, "Booking Quick List")
    _set_widths(
        ws,
        {
            "A": 16,
            "B": 18,
            "C": 46,
            "D": 22,
            "E": 26,
            "F": 14,
            "G": 42,
            "H": 46,
            "I": 62,
        },
    )
    _merge_title(
        ws,
        1,
        9,
        f"BOOKING QUICK LIST · {meta.get('name', '')} · {meta.get('dates', '')} · {meta.get('party_summary', '')}",
        NAVY,
        13,
    )
    _merge_title(
        ws,
        2,
        9,
        "Click the Attraction name for the official page, and Book Through for the lowest-price portal. Portal prices link to the Gantt table.",
        SECTION,
        10,
    )
    headers = [
        "Day",
        f"Time ({meta.get('timezone_label', 'CT')})",
        "Attraction",
        f"Regular Price (All {n})",
        f"Portal / Best Price (All {n})",
        "Savings ($)",
        "Book Through",
        "Address",
        "Quick Note",
    ]
    for col, header in enumerate(headers, start=1):
        _write(ws, 3, col, header, _fill(NAVY), _font(True, "FFFFFF", 10))

    row = 4
    paid_rows = []
    for day_index, day in enumerate(trip["days"]):
        fill = _fill(DAY_FILLS[day_index % len(DAY_FILLS)])
        for stop in day["stops"]:
            if stop.get("booking") is False:
                continue
            _write(ws, row, 1, day.get("short") or day["label"], fill)
            _write(ws, row, 2, stop.get("time", ""), fill)
            name_cell = _write(ws, row, 3, stop.get("name", ""), fill)
            official = stop.get("official_url")
            if official:
                name_cell.hyperlink = official
                name_cell.font = Font(name="Calibri", color="0563C1", underline="single")
            regular = stop.get("regular_all")
            portal = stop.get("portal_all")
            attraction_id = stop.get("attraction_id")
            if isinstance(regular, (int, float)):
                _write(ws, row, 4, float(regular), fill, fmt='"$"#,##0.00')
            else:
                _write(ws, row, 4, stop.get("price_label", regular if regular is not None else ""), fill)
            if attraction_id and attraction_id in price_cells:
                _write(ws, row, 5, price_cells[attraction_id], fill, fmt='"$"#,##0.00')
            elif isinstance(portal, (int, float)):
                _write(ws, row, 5, float(portal), fill, fmt='"$"#,##0.00')
            else:
                _write(ws, row, 5, stop.get("price_label", portal if portal is not None else ""), fill)
            _write(
                ws,
                row,
                6,
                f'=IF(AND(ISNUMBER(D{row}),ISNUMBER(E{row})),D{row}-E{row},"")',
                fill,
                fmt='"$"#,##0.00',
            )
            book_label = stop.get("book_through") or ""
            book_cell = _write(ws, row, 7, book_label, fill)
            book_url = stop.get("portal_url") or stop.get("official_url")
            if book_url:
                book_cell.hyperlink = book_url
                book_cell.font = Font(name="Calibri", color="0563C1", underline="single")
            _write(ws, row, 8, stop.get("address") or stop.get("pin") or "", fill)
            _write(ws, row, 9, stop.get("note", ""), fill)
            if stop.get("optional"):
                for col in range(1, 10):
                    ws.cell(row, col).fill = _fill(OPTIONAL)
            if stop.get("paid") and not stop.get("optional"):
                paid_rows.append(row)
            row += 1

    total_row = row
    _write(ws, total_row, 1, f"TOTAL PAID ATTRACTIONS (All {n})", _fill(GREEN), _font(True))
    ws.merge_cells(start_row=total_row, start_column=1, end_row=total_row, end_column=3)
    if paid_rows:
        d_sum = "+".join(f"D{r}" for r in paid_rows)
        e_sum = "+".join(f"E{r}" for r in paid_rows)
        _write(ws, total_row, 4, f"={d_sum}", _fill(GREEN), _font(True), '"$"#,##0.00')
        _write(ws, total_row, 5, f"={e_sum}", _fill(GREEN), _font(True), '"$"#,##0.00')
        _write(ws, total_row, 6, f"=D{total_row}-E{total_row}", _fill(GREEN), _font(True), '"$"#,##0.00')
    else:
        _write(ws, total_row, 4, 0, _fill(GREEN), fmt='"$"#,##0.00')
        _write(ws, total_row, 5, 0, _fill(GREEN), fmt='"$"#,##0.00')
        _write(ws, total_row, 6, f"=D{total_row}-E{total_row}", _fill(GREEN), fmt='"$"#,##0.00')
    for col in range(7, 10):
        _write(ws, total_row, col, "", _fill(GREEN))

    check_row = total_row + 1
    _write(ws, check_row, 1, "Cross-check vs Gantt attractions total", _fill(YELLOW), _font(True))
    ws.merge_cells(start_row=check_row, start_column=1, end_row=check_row, end_column=3)
    # Find the Gantt total by scanning later; use a SUM of linked portal cells.
    if paid_rows:
        _write(ws, check_row, 5, f"=E{total_row}", _fill(YELLOW), fmt='"$"#,##0.00')
    _write(ws, check_row, 6, "Portal total must match Gantt and Budget locked attractions.", _fill(YELLOW))
    ws.merge_cells(start_row=check_row, start_column=6, end_row=check_row, end_column=9)


def _build_drive(ws, trip: Mapping[str, Any]) -> None:
    meta = trip["trip"]
    avoid = bool(meta.get("avoid_tolls", True))
    extra_pins = trip.get("district_pins") or {}
    tz = meta.get("timezone_label", "CT")
    _apply_header_footer(ws, "Drive & GPS Stops")
    _set_widths(ws, {"A": 16, "B": 18, "C": 52, "D": 52, "E": 28, "F": 62})
    _merge_title(
        ws,
        1,
        6,
        f"DRIVE & GPS STOPS · {meta.get('name', '')} · {meta.get('dates', '')}",
        NAVY,
        14,
    )
    banner = meta.get(
        "avoid_tolls_banner",
        "AVOID TOLLS: on every drive, set Google Maps / Waze route options → Avoid tolls. "
        "Enter the GARAGE / LOT address below, not the attraction's front door, where they differ.",
    )
    _merge_title(ws, 2, 6, banner, "C65911", 11)
    headers = [
        "Day",
        f"Time ({tz})",
        "Stop / Leg",
        "Address to Enter (Garage / Lot)",
        "Google Maps (one tap)",
        "Parking Cost / Clearance / Tip",
    ]
    for col, header in enumerate(headers, start=1):
        _write(ws, 3, col, header, _fill(NAVY), _font(True, "FFFFFF", 10))

    row = 4
    for day_index, day in enumerate(trip["days"]):
        fill = _fill(DAY_FILLS[day_index % len(DAY_FILLS)])
        route = day.get("route") or {}
        _write(ws, row, 1, day.get("short") or day["label"], fill, _font(True))
        _write(ws, row, 2, route.get("time", ""), fill)
        _write(ws, row, 3, f"DAY ROUTE · {route.get('label', day['label'])}", fill, _font(True))
        _write(ws, row, 4, route.get("destination", ""), fill)
        overview = day_route_url(day, avoid_tolls=avoid)
        link = _write(ws, row, 5, f'=HYPERLINK("{overview}","Open day route")', fill)
        link.font = Font(name="Calibri", color="0563C1", underline="single")
        _write(ws, row, 6, route.get("note", "Full-day multi-stop route. Confirm Avoid Tolls."), fill)
        row += 1
        for stop in day["stops"]:
            pin = stop_pin(stop, extra_pins)
            _write(ws, row, 1, day.get("short") or day["label"], fill)
            _write(ws, row, 2, stop.get("time", ""), fill)
            _write(ws, row, 3, stop.get("name", ""), fill)
            _write(ws, row, 4, pin, fill)
            url = build_single_stop_url(pin, avoid_tolls=avoid and bool(stop.get("avoid_tolls", True)))
            cell = _write(ws, row, 5, f'=HYPERLINK("{url}","Open in Google Maps")', fill)
            cell.font = Font(name="Calibri", color="0563C1", underline="single")
            tip = stop.get("parking_tip") or stop.get("note", "")
            if stop.get("kind") == "drive":
                range_text = _drive_range_text(
                    stop,
                    holiday="christmas" in str(day.get("label", "")).lower(),
                    weekend=str(day.get("short", "")).lower().startswith(("sat", "sun")),
                )
                if range_text:
                    tip = f"{range_text}. {tip}".strip()
            _write(ws, row, 6, tip, fill)
            if stop.get("kind") == "drive":
                for col in range(1, 7):
                    ws.cell(row, col).fill = _fill(DRIVE)
            if stop.get("optional"):
                for col in range(1, 7):
                    ws.cell(row, col).fill = _fill(OPTIONAL)
                name_cell = ws.cell(row, 3)
                if not str(name_cell.value or "").upper().startswith("OPTIONAL"):
                    name_cell.value = f"OPTIONAL — {name_cell.value}"
            row += 1
        row += 1


def _inbound_leg_range(day: Mapping[str, Any], stop: Mapping[str, Any]) -> str:
    stops = list(day.get("stops") or [])
    try:
        index = stops.index(stop)
    except ValueError:
        index = -1
    previous_drive = None
    if index > 0:
        for prior in reversed(stops[:index]):
            if prior.get("kind") == "drive":
                previous_drive = prior
                break
    target = previous_drive or stop
    holiday = "christmas" in str(day.get("label", "")).lower()
    weekend = str(day.get("short", "")).lower().startswith(("sat", "sun"))
    return _drive_range_text(target, holiday=holiday, weekend=weekend)


def _build_route_maps(ws, trip: Mapping[str, Any], map_paths: list[Path]) -> None:
    meta = trip["trip"]
    extra_pins = trip.get("district_pins") or {}
    avoid = bool(meta.get("avoid_tolls", True))
    _apply_header_footer(ws, "Route Maps")
    _set_widths(ws, {"A": 6, "B": 18, "C": 42, "D": 52, "E": 42, "F": 14, "G": 3, "H": 18})
    _merge_title(
        ws,
        1,
        8,
        f"ROUTE MAPS · {meta.get('name', '')} · {meta.get('dates', '')}",
        NAVY,
        14,
    )
    _merge_title(
        ws,
        2,
        8,
        "One block per day. Left: numbered stops with verified prefix + ZIP. Right: annotated map. "
        "Google Sheets =IMAGE() needs a publicly fetchable URL; otherwise insert the PNG over the cells.",
        SECTION,
        10,
    )
    row = 4
    path_by_day = {path.stem: path for path in map_paths}
    for day_index, day in enumerate(trip["days"]):
        fill = _fill(DAY_FILLS[day_index % len(DAY_FILLS)])
        _section(ws, row, 8, day.get("label") or day.get("short") or f"Day {day_index + 1}")
        row += 1
        headers = ["#", "Time", "Stop", "Verified address (prefix + ZIP)", "Scheduled-time leg range", "Map"]
        for col, header in enumerate(headers, start=1):
            _write(ws, row, col, header, _fill(NAVY), _font(True, "FFFFFF", 9))
        row += 1
        block_start = row
        numbered = day_map_stops(day, extra_pins)
        by_name = {item["name"]: item for item in numbered}
        display_stops = []
        for stop in day.get("stops") or []:
            kind = str(stop.get("kind", "")).lower()
            if kind == "drive" and not stop.get("highway") and not stop.get("map_pin"):
                continue
            display_stops.append(stop)
        if not display_stops:
            display_stops = [stop for stop in day.get("stops") or [] if stop.get("kind") != "drive"]
        for stop in display_stops:
            mapped = by_name.get(stop.get("name"))
            number = mapped["number"] if mapped else ""
            try:
                pin = stop_pin(stop, extra_pins)
            except ValueError:
                pin = stop.get("address") or stop.get("pin") or ""
            row_fill = _fill(OPTIONAL) if stop.get("optional") else fill
            _write(ws, row, 1, number, row_fill, _font(True, size=10), align=Alignment(horizontal="center", vertical="center"))
            _write(ws, row, 2, stop.get("time", ""), row_fill, _font(size=9))
            label = stop.get("name", "")
            if stop.get("optional") and not str(label).upper().startswith("OPTIONAL"):
                label = f"OPTIONAL — {label}"
            _write(ws, row, 3, label, row_fill, _font(size=9))
            _write(ws, row, 4, pin, row_fill, _font(size=9))
            _write(ws, row, 5, _inbound_leg_range(day, stop), row_fill, _font(size=8))
            map_url = build_single_stop_url(pin, avoid_tolls=avoid and bool(stop.get("avoid_tolls", True))) if pin else ""
            map_cell = _write(ws, row, 6, "Map" if map_url else "", row_fill, align=Alignment(horizontal="center", vertical="center"))
            if map_url:
                map_cell.hyperlink = map_url
                map_cell.font = Font(name="Calibri", color="0563C1", underline="single", size=9)
            ws.row_dimensions[row].height = COMPACT_ROW_HEIGHT
            row += 1
        png = path_by_day.get(str(day.get("id") or ""))
        if png and png.exists():
            image = XLImage(str(png))
            image.width = 480
            image.height = 320
            ws.add_image(image, f"H{block_start}")
        note_row = max(row, block_start + 16)
        ws.merge_cells(start_row=note_row, start_column=1, end_row=note_row, end_column=6)
        _write(
            ws,
            note_row,
            1,
            "Solid numbered pins follow the driving path. Dashed OPT pins are optional and excluded from locked totals. "
            "A callout marks any long highway leg cropped so city stops stay readable. "
            "Embed note: =IMAGE() works only with a public URL; otherwise insert the image over cells.",
            _fill(YELLOW),
            _font(size=8),
        )
        row = note_row + 2
