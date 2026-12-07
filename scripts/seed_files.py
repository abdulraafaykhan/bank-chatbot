"""Sample files for the dashboard demo (docs/08 section 7b).

Bank documents of every previewable type are written to previews.sample_dir (bank_dirs reads them), parsed and chunked with the real parser and chunker,
so a seeded retrieval hit points at a location that exists. Customer uploads are small images and scanned PDFs, copied to originals/{doc_id}/ like a real
upload, with OCR blocks and field comparisons shaped like the rows the image reader stores. One customer document is left without its original,
which is how a preview that has expired looks.
"""

import csv
import json
import shutil
from datetime import timedelta
from hashlib import sha256
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from app import previews
from app.config import ROOT
from app.ingest.chunking import chunk_elements
from app.ingest.models import DocumentMeta, Element, utcnow
from app.ingest.parsers import parse_file
from app.rag import _snippet

PDF_PAGES = [
    ["Harbourline Bank - Savings account", "", "The monthly average balance for a savings account is Rs 5,000.", "Interest is credited to the account every quarter.", "A debit card is issued free with every savings account."],
    ["Home loan eligibility", "", "Applicants must be between 21 and 65 years old.", "The loan must end before the applicant turns 70.", "Salaried applicants need at least 2 years of service."],
    ["Fixed deposit rates", "", "12 months: 7.10 percent general, 7.60 percent senior.", "24 months: 7.25 percent general, 7.75 percent senior."],
]
SHEETS = {
    "Transfers": [["Channel", "Amount up to", "Fee"], ["NEFT online", "Rs 2,00,000", "Free"], ["NEFT branch", "Rs 2,00,000", "Rs 2 plus tax"], ["RTGS online", "Rs 5,00,000", "Rs 10 plus tax"], ["IMPS", "Rs 5,00,000", "Rs 5 plus tax"], ["UPI", "Rs 1,00,000", "Free"]],
    "Cards": [["Card", "Annual fee", "Waived above"], ["Classic debit", "Free", "None"], ["Platinum debit", "Rs 500", "Rs 50,000 spend"], ["Credit card", "Rs 999", "Rs 1,50,000 spend"]],
}
CSV_ROWS = [["Product", "Min age", "Max age", "Min income"], ["Savings account", "18", "None", "None"], ["Home loan", "21", "65", "Rs 25,000"], ["Personal loan", "23", "58", "Rs 20,000"], ["Credit card", "21", "60", "Rs 30,000"]]
MARKDOWN = """# Savings account FAQ

## Minimum balance
The monthly average balance for a savings account is Rs 5,000.
Falling below it for a month may attract a small fee.

## Interest
Interest is credited every quarter.
Senior citizens earn an extra 0.5 percent on fixed deposits.

## Closing an account
Visit a branch with a valid identity proof.
"""
TEXT = """# Reporting fraud
Call the fraud desk or block the card in the app.
File a complaint within 3 days of the transaction.

# What we never ask
We never ask for your PIN or full card number on a call.
"""
PRODUCTS = {
    "savings": {"min_balance": 5000, "interest_credit": "quarterly"},
    "fixed_deposit": {"min_tenure_months": 7, "max_tenure_months": 120, "rates": [{"tenure_months": 12, "general": 7.10, "senior": 7.60}, {"tenure_months": 24, "general": 7.25, "senior": 7.75}]},
    "home_loan": {"min_age": 21, "max_age": 65, "max_tenure_years": 30},
}
SLIDES = [("Festive offers", ["Zero fee on new savings accounts", "Extra 0.25 percent on 12 month deposits"], None, "Offers run until 31 December."),
          ("Card offers", [], [["Card", "Offer"], ["Platinum debit", "5 percent cashback"], ["Credit card", "No fee for a year"]], ""),
          ("Terms", ["Offers cannot be combined", "Subject to bank approval"], None, "Read the terms aloud.")]
RATES_TABLE = [["Tenure", "General", "Senior"], ["12 months", "7.10%", "7.60%"], ["24 months", "7.25%", "7.75%"], ["36 months", "7.30%", "7.80%"], ["60 months", "7.00%", "7.50%"]]
STATEMENT_TABLE = [["Date", "Details", "Amount"], ["02 Nov", "ATM withdrawal", "2,000.00"], ["05 Nov", "Salary credit", "45,000.00"], ["09 Nov", "UPI payment", "1,250.00"]]
# (row, column) of a body cell -> what the OCR read there when it was not right.
TABLES = {"png": [RATES_TABLE], "pdf": [RATES_TABLE, STATEMENT_TABLE]}
RATES_FLAWS = {(2, 1): "7.2S%"}
STATEMENT_FLAWS = {(1, 2): "2,600.00"}
NOT_RETRIEVED = {"sample_card_policy.docx"}


def doc_id_of(name: str) -> str:
    return "doc_" + sha256(name.encode()).hexdigest()[:24]


def _pdf(path: Path):
    import pymupdf

    book = pymupdf.open()
    for lines in PDF_PAGES:
        page = book.new_page(width=420, height=300)
        for number, line in enumerate(lines):
            page.insert_text((36, 50 + number * 24), line, fontsize=12)
    book.save(path)


def _xlsx(path: Path):
    import openpyxl

    book = openpyxl.Workbook()
    book.remove(book.active)
    for name, rows in SHEETS.items():
        sheet = book.create_sheet(name)
        for row in rows:
            sheet.append(row)
    book.save(path)


def _csv(path: Path):
    with path.open("w", newline="", encoding="utf-8") as handle:
        csv.writer(handle).writerows(CSV_ROWS)


def _pptx(path: Path):
    from pptx import Presentation
    from pptx.util import Inches

    deck = Presentation()
    for title, bullets, table, notes in SLIDES:
        slide = deck.slides.add_slide(deck.slide_layouts[5 if table else 1])
        slide.shapes.title.text = title
        if table:
            shape = slide.shapes.add_table(len(table), len(table[0]), Inches(1), Inches(2), Inches(8), Inches(1.5))
            for r, row in enumerate(table):
                for c, value in enumerate(row):
                    shape.table.cell(r, c).text = value
        else:
            slide.placeholders[1].text = "\n".join(bullets)
        if notes:
            slide.notes_slide.notes_text_frame.text = notes
    deck.save(path)


def _docx(path: Path):
    from docx import Document

    document = Document()
    document.add_heading("Card and cheque policy", 1)
    document.add_paragraph("A lost card must be blocked at once from the app or the fraud desk.")
    document.add_heading("Cheque books", 2)
    document.add_paragraph("A cheque book of 25, 50 or 100 leaves can be requested once a month.")
    table = document.add_table(rows=3, cols=2)
    for r, row in enumerate([["Leaves", "Delivery"], ["25", "5 days"], ["50", "5 days"]]):
        for c, value in enumerate(row):
            table.cell(r, c).text = value
    document.save(path)


WRITERS = {"sample_rate_card.pdf": _pdf, "sample_fees.xlsx": _xlsx, "sample_eligibility.csv": _csv, "sample_offers.pptx": _pptx, "sample_card_policy.docx": _docx,
           "sample_savings_faq.md": lambda path: path.write_text(MARKDOWN, encoding="utf-8"), "sample_fraud_policy.txt": lambda path: path.write_text(TEXT, encoding="utf-8"),
           "sample_products.json": lambda path: path.write_text(json.dumps(PRODUCTS, indent=2), encoding="utf-8")}


def _sheet(title: str, table: list, flaws: dict, rng, *, low: bool):
    """A table drawn as an image, with the boxes of every drawn word: (image, blocks, fields). `flaws` are cells the OCR misread."""
    font = ImageFont.load_default(size=24)
    columns = [60, 360, 620]
    image = Image.new("RGB", (900, 150 + len(table) * 56), "white")
    draw = ImageDraw.Draw(image)
    draw.text((60, 28), title, fill="black", font=font)
    blocks, fields = [], []
    for r, row in enumerate(table):
        for c, text in enumerate(row):
            origin = (columns[c], 100 + r * 56)
            x0, y0, x1, y1 = draw.textbbox(origin, text, font=font)
            draw.text(origin, text, fill="black", font=font)
            flawed = (r, c) in flaws
            confidence = rng.uniform(0.5, 0.66) if flawed else rng.uniform(0.62, 0.95) if low else rng.uniform(0.88, 0.995)
            read = flaws.get((r, c), text)
            blocks.append({"text": read, "conf": round(confidence, 3), "bbox": [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]})
            if r:
                fields.append({"field": f"row {r} / col {table[0][c]}", "ocr": read, "vlm": text, "match": "mismatch" if flawed else "match", "resolved_by": "reread" if flawed and not low else None, "box": [x0, y0, x1, y1]})
    return image, blocks, fields


class SampleFiles:
    """Writes the sample files and builds the obs_documents rows; `places` are the chunks a seeded search can hit."""

    def __init__(self, rng, created_at):
        self.rng, self.created_at = rng, created_at
        self.rows, self.places, self.counts = [], [], {}
        self.folder = ROOT / previews.settings()["sample_dir"]
        self.folder.mkdir(parents=True, exist_ok=True)
        for name, write in WRITERS.items():
            self._bank(name, write)

    def _bank(self, name: str, write):
        path = self.folder / name
        write(path)
        elements, total, _ = parse_file(path)
        document = {**DocumentMeta(title=name.rsplit(".", 1)[0].replace("_", " ")).model_dump(), "doc_id": doc_id_of(name), "owner_key": "bank", "namespace": "bank", "filename": name,
                    "mime": path.suffix.lstrip("."), "size_bytes": path.stat().st_size, "created_at": self.created_at, "processing_state": "ready", "pages_total": total, "review_flags": [], "status_reason": []}
        _, chunks = chunk_elements(elements, document)
        document["counts"] = {"chunks": len(chunks)}
        self.rows.append({**previews.build_row(document, elements), "seeded": True})
        if name not in NOT_RETRIEVED:
            self.places += [{"doc_id": document["doc_id"], "document": name, "chunk_id": chunk["chunk_id"], "location": chunk["location"], "snippet": _snippet(chunk), "kind": chunk["kind"], "text": chunk["text"]} for chunk in chunks]

    def find(self, keyword: str) -> dict | None:
        """The place whose text holds a keyword; a single table row is preferred to the table around it."""
        return next((place for place in sorted(self.places, key=lambda item: item["kind"] != "table_row") if keyword in place["text"]), None)

    def customer(self, kind: str, session_id: str, doc_id: str, when, entries: list, name: str | None = None, *, keep=True) -> dict:
        """A customer upload read by OCR and the VLM: `png` is one table image, `pdf` is a scan of two pages. Returns the obs_documents row."""
        rng = self.rng
        sheets = [("Fixed deposit rates", RATES_TABLE, RATES_FLAWS, False)] + ([("Account statement", STATEMENT_TABLE, STATEMENT_FLAWS, True)] if kind == "pdf" else [])
        name = name or ("rates.png" if kind == "png" else "statement.pdf")
        drawn = [_sheet(title, table, flaws, rng, low=low) for title, table, flaws, low in sheets]
        target = previews.original_target(doc_id, kind)
        if keep:
            target.parent.mkdir(parents=True, exist_ok=True)
            if kind == "png":
                drawn[0][0].save(target)
            else:
                import io

                import pymupdf

                book = pymupdf.open()
                for image, *_ in drawn:
                    page = book.new_page(width=image.width / 2, height=image.height / 2)
                    data = io.BytesIO()
                    image.save(data, format="PNG")
                    page.insert_image(page.rect, stream=data.getvalue())
                book.save(target)
        extractions, elements, flags = [], [], []
        for number, ((title, table, _, low), (image, blocks, fields)) in enumerate(zip(sheets, drawn), 1):
            confidence = sum(block["conf"] for block in blocks) / len(blocks)
            page_flags = ["field_mismatch:row 1 / col Amount"] if low else []
            flags += [{"page": number, "reason": reason} for reason in page_flags]
            extractions.append({"extraction_id": "ext_" + sha256(f"{doc_id}|{number}".encode()).hexdigest()[:24], "doc_id": doc_id, "owner_key": session_id, "page": number, "bbox": None,
                                "ocr": {"ran": True, "size": list(image.size), "blocks": blocks}, "vlm": {"ran": True}, "compare": {"status": "disagree" if low else "agree", "fields": fields},
                                "result": {"method": "vlm", "classification": "table", "confidence": round(confidence, 4), "flags": page_flags, "size": list(image.size)}})
            elements.append(Element(type="text", content="\n".join(" | ".join(row) for row in table), page=number, source_method="vlm"))
        document = {"doc_id": doc_id, "owner_key": session_id, "filename": name, "mime": kind, "size_bytes": target.stat().st_size if keep else 40000, "created_at": when,
                    "processing_state": "partial" if entries else "ready", "attachment": {"status": "Partial" if entries else "Ready"}, "pages_total": len(sheets),
                    "counts": {"chunks": 2 * len(sheets), "ocr_pages": len(sheets), "vlm_pages": len(sheets)}, "review_flags": flags, "status_reason": entries}
        row = {**previews.build_row(document, elements, extractions), "seeded": True}
        # Seeded rows are shown for as long as the demo runs; a real upload's copy is deleted after previews.customer_retention_days.
        row["expires_at"] = utcnow() + timedelta(days=previews.settings()["customer_retention_days"])
        self.rows.append(row)
        return row

    def expired(self, session_id: str, when) -> dict:
        """An upload whose original is gone: the row stays, the preview reads "expired"."""
        row = self.customer("png", session_id, "doc_" + sha256(b"expired").hexdigest()[:24], when, [], "old_rates.png", keep=False)
        row.update(preview="expired", expires_at=when + timedelta(days=previews.settings()["customer_retention_days"]))
        return row


def remove_files(rows: list[dict]) -> None:
    """Delete the stored originals and cached previews of seeded customer documents."""
    for row in rows:
        if row.get("owner") == "customer":
            for folder in ("originals", "previews"):
                shutil.rmtree(previews.root() / folder / row["doc_id"], ignore_errors=True)
