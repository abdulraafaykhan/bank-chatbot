"""Local parsers emit elements without making embedding or vision calls."""

import base64
import json
import re
from pathlib import Path

from app.config import get_settings
from app.ingest.models import Element
from app.ingest.validation import InvalidFile
from app.log import log


def picture(
    blob: bytes, page: int, *, bbox=None, section="", mime="image/png"
) -> Element:
    return Element(
        type="image",
        content={"base64": base64.b64encode(blob).decode(), "mime": mime},
        page=page,
        bbox=bbox,
        section=section,
        source_method="image",
    )


def embedded(blob: bytes, page: int, *, bbox=None, mime="image/png") -> Element | None:
    """A picture inside a document (not a page render, not the upload itself); None when it is too small to carry content."""
    import io

    from PIL import Image

    try:
        with Image.open(io.BytesIO(blob)) as image:
            small = image.width * image.height < get_settings().knowledge["parsing"]["embedded_image_min_pixels"]
    except Exception:
        small = False
    if small:
        log.step("PARSE", "small embedded image skipped", page=page, why="too small to carry content (an icon, bullet or rule)")
        return None
    element = picture(blob, page, bbox=bbox, mime=mime)
    element.content["embedded"] = True
    return element


def drop_repeated(elements: list) -> list:
    """A picture that sits on several pages is a letterhead or logo, not content."""
    pages = {}
    for element in elements:
        if element.type == "image" and element.content.get("embedded"):
            pages.setdefault(element.content["base64"], set()).add(element.page)
    repeated = {image for image, found in pages.items() if len(found) >= get_settings().knowledge["parsing"]["embedded_image_repeat_pages"]}
    if repeated:
        log.step("PARSE", "repeated embedded image skipped", images=len(repeated), why="the same picture on several pages is a letterhead or logo")
    return [element for element in elements if not (element.type == "image" and element.content.get("embedded") and element.content["base64"] in repeated)]


def table(
    rows, page: int, *, section="", sheet=None, method="table_parser"
) -> Element | None:
    rows = [["" if cell is None else str(cell).strip() for cell in row] for row in rows]
    rows = [row for row in rows if any(row)]
    if len(rows) < 2:
        return None
    width = max(map(len, rows))
    rows = [row + [""] * (width - len(row)) for row in rows]
    return Element(
        type="table",
        content={"columns": rows[0], "rows": rows[1:], "title": section},
        page=page,
        sheet=sheet,
        section=section,
        source_method=method,
    )


def _pdf(path: Path, customer: bool):
    import pdfplumber
    import pymupdf

    cfg = get_settings()
    elements, scanned, processed = [], 0, 0
    with pymupdf.open(path) as doc:
        if doc.needs_pass:
            raise InvalidFile(cfg.knowledge["parsing"]["pdf_password_error"])
        total = len(doc)
        end = min(total, cfg.uploads["digital_pages_per_file"]) if customer else total
        with pdfplumber.open(path) as tables_doc:
            for number in range(end):
                page = doc[number]
                text = page.get_text("text").strip()
                digital = (
                    len(re.sub(r"\s", "", text))
                    >= cfg.knowledge["parsing"]["digital_min_chars"]
                )
                if digital:
                    elements.append(
                        Element(
                            type="text",
                            content=text,
                            page=number + 1,
                            source_method="text_layer",
                        )
                    )
                    for rows in tables_doc.pages[number].extract_tables():
                        item = table(rows, number + 1)
                        if item:
                            elements.append(item)
                    for info in page.get_image_info(xrefs=True):
                        xref = info.get("xref", 0)
                        if xref:
                            data = doc.extract_image(xref)
                            picture_element = embedded(data["image"], number + 1, bbox=list(info["bbox"]), mime=f"image/{data['ext']}")
                            if picture_element:
                                elements.append(picture_element)
                else:
                    if customer and scanned >= cfg.uploads["scanned_pages_per_file"]:
                        break
                    scanned += 1
                    pix = page.get_pixmap(dpi=cfg.ocr["render_dpi"])
                    elements.append(picture(pix.tobytes("png"), number + 1))
                processed += 1
                log.step("PARSE", "PDF page", page=number + 1, digital=digital)
    return drop_repeated(elements), total, processed


def _pptx(path: Path, customer: bool):
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE_TYPE

    presentation = Presentation(path)
    elements = []
    total = len(presentation.slides)
    end = (
        min(total, get_settings().uploads["digital_pages_per_file"])
        if customer
        else total
    )

    def shape_elements(shape, page):
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            for child in shape.shapes:
                shape_elements(child, page)
        elif shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
            picture_element = embedded(shape.image.blob, page, mime=shape.image.content_type)
            if picture_element:
                elements.append(picture_element)
        elif shape.has_table:
            item = table(
                [[cell.text for cell in row.cells] for row in shape.table.rows], page
            )
            if item:
                elements.append(item)
        elif shape.has_text_frame and shape.text.strip():
            elements.append(
                Element(
                    type="text",
                    content=shape.text,
                    page=page,
                    source_method="text_layer",
                )
            )

    for number, slide in enumerate(presentation.slides):
        if number >= end:
            break
        for shape in slide.shapes:
            shape_elements(shape, number + 1)
        if slide.has_notes_slide:
            notes = slide.notes_slide.notes_text_frame.text
            if notes.strip():
                elements.append(
                    Element(
                        type="text",
                        content=notes,
                        page=number + 1,
                        section="Notes",
                        source_method="text_layer",
                    )
                )
    return drop_repeated(elements), total, end


def _docx(path: Path, customer: bool):
    from docx import Document
    from docx.oxml.ns import qn

    doc = Document(path)
    elements, section = [], ""
    for paragraph in doc.paragraphs:
        if paragraph.style.name.startswith("Heading"):
            section = paragraph.text
        if paragraph.text.strip():
            elements.append(
                Element(
                    type="text",
                    content=paragraph.text,
                    page=1,
                    section=section,
                    source_method="text_layer",
                )
            )
    for native in doc.tables:
        item = table([[cell.text for cell in row.cells] for row in native.rows], 1)
        if item:
            elements.append(item)
    for shape in doc.inline_shapes:
        for blip in shape._inline.iter(qn("a:blip")):
            part = doc.part.related_parts[blip.get(qn("r:embed"))]
            picture_element = embedded(part.blob, 1, mime=part.content_type)
            if picture_element:
                elements.append(picture_element)
    return elements, 1, 1


def _grid(rows):
    # A title row is not a header; prefer the first populated, mostly textual row.
    scan = get_settings().knowledge["parsing"]["header_scan_rows"]
    rows = [list(row) for row in rows]
    for index, row in enumerate(rows[:scan]):
        values = [
            str(value).strip()
            for value in row
            if value is not None and str(value).strip()
        ]
        if (
            len(values) >= 2
            and sum(bool(re.search(r"[A-Za-z]", value)) for value in values)
            >= len(values) / 2
        ):
            return rows[index:]
    return rows


def _spreadsheet(path: Path, customer: bool):
    import openpyxl
    import pandas as pd

    elements = []
    if path.suffix.lower() == ".csv":
        frame = pd.read_csv(
            path,
            header=None,
            dtype=str,
            keep_default_na=False,
            sep=None,
            engine="python",
        )
        item = table(
            _grid(frame.values.tolist()),
            1,
            section=path.stem,
            sheet=path.stem,
            method="spreadsheet",
        )
        return ([item] if item else []), 1, 1
    book = openpyxl.load_workbook(path, data_only=True)
    end = (
        min(len(book.worksheets), get_settings().uploads["digital_pages_per_file"])
        if customer
        else len(book.worksheets)
    )
    try:
        for number, sheet in enumerate(book.worksheets[:end]):
            # Populate merged labels before detecting headers so their meaning is retained.
            for merged in list(sheet.merged_cells.ranges):
                value = sheet.cell(merged.min_row, merged.min_col).value
                sheet.unmerge_cells(str(merged))
                for row in sheet.iter_rows(
                    min_row=merged.min_row,
                    max_row=merged.max_row,
                    min_col=merged.min_col,
                    max_col=merged.max_col,
                ):
                    for cell in row:
                        cell.value = value
            item = table(
                _grid(sheet.values),
                number + 1,
                section=sheet.title,
                sheet=sheet.title,
                method="spreadsheet",
            )
            if item:
                elements.append(item)
        return elements, len(book.worksheets), end
    finally:
        book.close()


def json_path(parent: str, key) -> str:
    """$.key, or $['odd key'] when the key is not a plain identifier; list items are $[3]."""
    if isinstance(key, int):
        return f"{parent}[{key}]"
    return f"{parent}.{key}" if re.fullmatch(r"[A-Za-z_]\w*", key) else f"{parent}['{key}']"


def _json(path: Path, customer: bool):
    """One text element per top-level key or list item; the location keeps its JSON path so a hit can say where it came from."""
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    items = list(data.items()) if isinstance(data, dict) else list(enumerate(data)) if isinstance(data, list) else [(None, data)]
    elements = []
    for key, value in items:
        where = "$" if key is None else json_path("$", key)
        elements.append(Element(type="text", content=f"{where}\n{json.dumps(value, indent=2, ensure_ascii=False)}", page=1, section=where, source_method="text_layer", location={"kind": "json", "path": where}))
    return elements, 1, 1


def parse_file(path: Path, *, customer: bool = False):
    ext = path.suffix.lower()
    with log.span("PARSE", "parse file", extension=ext):
        try:
            if ext == ".pdf":
                return _pdf(path, customer)
            if ext == ".pptx":
                return _pptx(path, customer)
            if ext == ".docx":
                return _docx(path, customer)
            if ext in {".xlsx", ".csv"}:
                return _spreadsheet(path, customer)
            if ext == ".json":
                return _json(path, customer)
            if ext in {".md", ".txt"}:
                elements, section, buffer, start, number = [], "", [], 1, 0

                def flush(end):
                    # The line numbers are those of the file, so a preview can show the same numbers.
                    elements.append(Element(type="text", content="\n".join(buffer), page=1, section=section, source_method="text_layer", location={"kind": "lines", "start": start, "end": max(start, end), "section": section}))

                for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
                    if line.startswith("#"):
                        if buffer:
                            flush(number - 1)
                        section, buffer, start = line.lstrip("# "), [], number + 1
                    else:
                        buffer.append(line)
                if buffer:
                    flush(number)
                return elements, 1, 1
            return (
                [
                    picture(
                        path.read_bytes(),
                        1,
                        mime=f"image/{'jpeg' if ext in {'.jpg', '.jpeg'} else ext[1:]}",
                    )
                ],
                1,
                1,
            )
        except InvalidFile:
            raise
        except Exception as exc:
            log.step("PARSE", "failed", error=type(exc).__name__)
            raise InvalidFile(
                get_settings().knowledge["parsing"]["corrupt_error"]
            ) from None
