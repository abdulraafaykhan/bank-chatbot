"""Where in a file a chunk came from: page, slide, sheet and rows, lines, JSON path, section or image.

A location is a small dict, stored on chunks and sections at ingest and on every retrieval hit. Chunks stored before locations
existed are read through of_chunk(), which derives the best location from the fields they already have.
"""

SPREADSHEETS = {"xlsx", "csv"}
IMAGES = {"png", "jpg", "jpeg", "webp"}


def for_element(element, document: dict) -> dict:
    """The location of a parsed element. Parsers that know more (lines, a JSON path) set element.location themselves."""
    if element.location:
        return dict(element.location)
    kind = document.get("mime")
    if kind == "pptx":
        return {"kind": "slide", "slide": element.page}
    if kind in SPREADSHEETS:
        return {"kind": "sheet", "sheet": element.sheet or element.section}
    if kind in IMAGES:
        return {"kind": "image"}
    if kind in {"docx", "md", "txt"}:
        return {"kind": "section", "section": element.section}
    return {"kind": "page", "page": element.page}


def of_chunk(row: dict) -> dict:
    """The stored location, or one derived from the page and section path of an older chunk."""
    if row.get("location"):
        return row["location"]
    if row.get("kind") in {"table", "table_row"} and row.get("section_path") and not row.get("page"):
        return {"kind": "sheet", "sheet": row["section_path"]}
    return {"kind": "page", "page": row.get("page") or 1}


def rows_text(rows) -> str:
    return "" if not rows else f", row {rows[0]}" if rows[0] == rows[1] else f", rows {rows[0]}\u2013{rows[1]}"


def label(location: dict | None) -> str:
    """A short human label: "page 3", "slide 2", "sheet Rates, rows 3\u20137", "lines 10\u201322", "$.items[2]", "section Fees"."""
    if not location:
        return ""
    kind = location.get("kind")
    if kind == "page":
        text = f"page {location.get('page')}"
    elif kind == "slide":
        text = f"slide {location.get('slide')}"
    elif kind == "sheet":
        text = f"sheet {location.get('sheet')}"
    elif kind == "lines":
        text = f"lines {location['start']}\u2013{location['end']}" if location["start"] != location["end"] else f"line {location['start']}"
    elif kind == "json":
        text = str(location.get("path") or "$")
    elif kind == "section":
        text = f"section {location.get('section')}" if location.get("section") else "document"
    else:
        text = "image"
    return text + rows_text(location.get("rows"))


def page_index(location: dict | None) -> int:
    """The 0-based preview index a location points at: the page or slide, the sheet is resolved by the caller, everything else is index 0."""
    if not location:
        return 0
    kind = location.get("kind")
    return max(0, int(location.get("page" if kind == "page" else "slide") or 1) - 1) if kind in {"page", "slide"} else 0
