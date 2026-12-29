import xml.etree.ElementTree as ET
from pathlib import Path

from openpyxl import load_workbook

from road_trip_agent.cli import main
from road_trip_agent.exporters.kml_exporter import render_kml
from road_trip_agent.exporters.markdown_routes import render_routes_markdown
from road_trip_agent.exporters.xlsx_exporter import export_xlsx
from road_trip_agent.trip import load_trip

FIXTURE = Path(__file__).resolve().parents[1] / "examples" / "chicago-dec-2026.yaml"
ERROR_STRINGS = ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#ERROR!")
NS = {"kml": "http://www.opengis.net/kml/2.2"}


def test_kml_has_three_folders_and_all_placemarks():
    trip = load_trip(FIXTURE)
    xml = render_kml(trip)
    root = ET.fromstring(xml)
    folders = root.findall(".//kml:Folder", NS)
    assert len(folders) == 3
    placemarks = root.findall(".//kml:Placemark", NS)
    # Thu 4 + Fri 6 + Sat 3 parking-first pins
    assert len(placemarks) == 13
    names = [folder.find("kml:name", NS).text for folder in folders]
    assert names[0].startswith("Thu Dec 24")
    assert names[1].startswith("Fri Dec 25")
    assert names[2].startswith("Sat Dec 26")
    assert "style-thu" in xml
    assert "&amp;" in render_kml(
        {
            **trip,
            "days": [
                {
                    **trip["days"][0],
                    "stops": [
                        {
                            **trip["days"][0]["stops"][1],
                            "kml": True,
                            "name": "A & B",
                            "kml_name": "A & B",
                        }
                    ],
                }
            ],
        }
    )


def test_inline_markdown_has_multistop_and_single_stop_sections():
    trip = load_trip(FIXTURE)
    text = render_routes_markdown(trip)
    assert "## Section A: Full-Day Multi-Stop Google Maps Routes" in text
    assert "## Section B: One-Tap Single-Stop Links" in text
    assert "avoid=tolls" in text
    assert "%7C" in text
    assert "origin=" in text
    # Single-stop lines omit origin
    single_lines = [
        line for line in text.splitlines() if line.startswith("- Thu Dec 24") or line.startswith("- Fri") or line.startswith("- Sat")
    ]
    assert single_lines
    for line in single_lines:
        assert "origin=" not in line
        assert "destination=" in line
    assert "2309%20W%20Devon" in text or "2309 W Devon" in text
    assert "8601%20N%20Menard" in text or "8601 N Menard" in text
    assert "$724.09" in text
    assert "$220.10" in text


def test_xlsx_five_tabs_formulas_and_no_error_strings(tmp_path):
    trip = load_trip(FIXTURE)
    path = tmp_path / "trip_plan.xlsx"
    export_xlsx(trip, path)
    wb = load_workbook(path)
    assert wb.sheetnames == [
        "Final Budget & Checklist",
        "Itinerary Gantt",
        "Booking Quick List",
        "Drive & GPS Stops",
        "Route Maps",
    ]

    formulas = []
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                value = cell.value
                if value is None:
                    continue
                text = str(value)
                for err in ERROR_STRINGS:
                    assert err not in text
                if isinstance(value, str) and value.startswith("="):
                    formulas.append(value)

    assert formulas, "workbook must contain real Excel formulas"
    booking = wb["Booking Quick List"]
    headers = [booking.cell(3, col).value for col in range(1, 10)]
    assert headers[0] == "Day"
    assert headers[2] == "Attraction"
    assert headers[5] == "Savings ($)"
    savings_formulas = [
        booking.cell(row, 6).value
        for row in range(4, booking.max_row + 1)
        if isinstance(booking.cell(row, 6).value, str)
    ]
    assert any(
        formula.startswith("=IF(AND(ISNUMBER(D") and "ISNUMBER(E" in formula
        for formula in savings_formulas
    )
    # Portal prices formula-link to the Gantt sheet
    portal_links = [
        booking.cell(row, 5).value
        for row in range(4, booking.max_row + 1)
        if isinstance(booking.cell(row, 5).value, str)
    ]
    assert any("Itinerary Gantt" in str(value) for value in portal_links)

    budget = wb["Final Budget & Checklist"]
    budget_formulas = [
        str(cell.value)
        for row in budget.iter_rows()
        for cell in row
        if isinstance(cell.value, str) and cell.value.startswith("=")
    ]
    assert any("/C" in formula or "/$" in formula or formula.startswith("=B") for formula in budget_formulas)
    assert any(formula.startswith("=SUM(") for formula in budget_formulas)

    drive = wb["Drive & GPS Stops"]
    banner = str(drive.cell(2, 1).value)
    assert "AVOID TOLLS" in banner
    hyperlinks = [
        str(cell.value)
        for row in drive.iter_rows()
        for cell in row
        if isinstance(cell.value, str) and "HYPERLINK" in cell.value
    ]
    assert hyperlinks
    assert any("avoid=tolls" in item for item in hyperlinks)
    assert any("origin=" not in item and "destination=" in item for item in hyperlinks)

    gantt = wb["Itinerary Gantt"]
    headers = [gantt.cell(3, col).value for col in range(1, 6)]
    assert headers == ["Day", "Time", "Activity", "Site", "Map"]
    orange = 0
    tags = []
    notes = 0
    compact_rows = 0
    for row in gantt.iter_rows(min_row=4, max_row=20, min_col=6, max_col=24):
        for cell in row:
            fill = cell.fill.fgColor.rgb if cell.fill and cell.fill.fgColor else ""
            if fill and "F4B183" in str(fill):
                orange += 1
            if cell.value in {"HP", "Roast", "360", "Lunch", "Jumu'ah", "Drive", "OPT"}:
                tags.append(cell.value)
    for row_idx in range(4, 16):
        height = gantt.row_dimensions[row_idx].height
        if height and 25 <= height <= 32:
            compact_rows += 1
        activity = gantt.cell(row_idx, 3)
        if activity.comment is not None:
            notes += 1
        site = gantt.cell(row_idx, 4)
        mapped = gantt.cell(row_idx, 5)
        if mapped.hyperlink:
            target = str(mapped.hyperlink.target)
            assert "origin=" not in target
            assert "destination=" in target
        if site.value == "Site":
            assert site.hyperlink
    assert orange > 0
    assert tags
    assert notes > 0
    assert compact_rows > 0
    map_header = str(gantt.cell(4, 5).hyperlink.target) if gantt.cell(4, 5).hyperlink else ""
    if map_header:
        assert "60647" in map_header or "%2060647" in map_header

    drive_addresses = [
        str(drive.cell(row, 4).value or "")
        for row in range(4, drive.max_row + 1)
    ]
    assert any(addr == "8601 N Menard Ave, Morton Grove, IL 60053" for addr in drive_addresses)
    optional_drive = [
        drive.cell(row, 3).value
        for row in range(4, drive.max_row + 1)
        if drive.cell(row, 3).value and "OPTIONAL" in str(drive.cell(row, 3).value)
    ]
    assert optional_drive

    maps = wb["Route Maps"]
    maps_text = " ".join(
        str(cell.value)
        for row in maps.iter_rows()
        for cell in row
        if cell.value
    )
    assert "Verified address" in maps_text
    assert "IMAGE()" in maps_text
    assert "8601 N Menard Ave, Morton Grove, IL 60053" in maps_text
    assert maps._images
    assert (tmp_path / "maps" / "thu.png").exists()


def test_cli_export_all_and_validate(tmp_path):
    out = tmp_path / "outputs"
    assert main(["validate", str(FIXTURE)]) == 0
    assert main(["export-all", str(FIXTURE), "--out", str(out)]) == 0
    assert (out / "trip_plan.xlsx").exists()
    assert (out / "maps" / "fri.png").exists()
    assert (out / "trip_mymaps.kml").exists()
    routes = (out / "routes_inline.md").read_text(encoding="utf-8")
    assert "Section A: Full-Day Multi-Stop Google Maps Routes" in routes
    assert "Section B: One-Tap Single-Stop Links" in routes
