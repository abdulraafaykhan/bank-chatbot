"""Scoring OCR against the gold set: what each field of each slip read as, and whether the app would have caught a wrong value.

A field falls in one of five buckets (the four you asked for plus the false alarm):
  correct_accepted  right, and nothing flagged it
  correct_flagged   right, but flagged anyway (a false alarm; it lowers flag precision)
  wrong_caught      wrong, and flagged (the app asked for a check)
  wrong_silent      wrong, and not flagged: the failure that matters
  missing           nothing was shown for the field. That includes a value the app withheld after OCR and the model disagreed (the customer sees
                    "[unreadable]"); the stored flags say why. A wrong number was kept from the customer, so it is not a silent wrong
Values are compared with the app's own normalisation (app/ingest/fields.py: paise for amounts, ISO dates, ids without case, spaces or
confusables, lower-cased text). Flag precision is wrong_caught over flagged fields that have a value; flag recall is wrong_caught over
wrong fields. A missing field is neither: it is its own bucket.
"""
import re
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

DEGRADED_ORDER = ["clean", "blur", "rotate", "lowcontrast", "noise", "jpeg"]
BUCKETS = ["correct_accepted", "correct_flagged", "wrong_caught", "wrong_silent", "missing"]
IMAGE_WIDE_FLAGS = {"unreadable_image", "vlm_page_limit"}


def squash(name) -> str:
    return " ".join(re.sub(r"[^0-9a-z]+", " ", str(name).casefold()).split())


def levenshtein(a: str, b: str) -> int:
    previous = list(range(len(b) + 1))
    for i, char in enumerate(a, 1):
        current = [i]
        for j, other in enumerate(b, 1):
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (char != other)))
        previous = current
    return previous[-1]


def cer(truth: str, value: str | None) -> float:
    """Character error rate: edits needed to turn the value into the truth, over the truth's length. A missing value is 1.0."""
    if not value or not value.strip():
        return 1.0
    return levenshtein(" ".join(truth.split()), " ".join(value.split())) / max(1, len(" ".join(truth.split())))


def kind_of(field: str, types: dict) -> str:
    """The app's own type for a field it knows; the gold set's type for the two it does not (transaction type, branch code)."""
    from app.config import get_settings
    known = get_settings().knowledge["images"]["fields"]
    return known[field]["type"] if field in known else types[field]


def classify(kind: str, truth: str, value: str | None, flagged: bool) -> str:
    from app.ingest.fields import normalize
    if value is None or not str(value).strip():
        return "missing"
    right = normalize(kind, value) == normalize(kind, truth)
    return ("correct_flagged" if flagged else "correct_accepted") if right else ("wrong_caught" if flagged else "wrong_silent")


def score_image(truth: dict, extraction: dict, types: dict) -> dict:
    """{field: {truth, value, bucket, flagged, confidence, flags, cer (names), exact (amounts)}} for every field of the slip."""
    scored = {}
    for field, true_value in truth.items():
        got = extraction["fields"].get(field) or {}
        flagged = bool(got.get("flagged"))
        kind = kind_of(field, types)
        row = {"truth": true_value, "value": got.get("value"), "flagged": flagged, "confidence": got.get("confidence"), "flags": got.get("flags", [])}
        row["bucket"] = classify(kind, true_value, row["value"], flagged)
        if field == "name":
            row["cer"] = cer(true_value, row["value"])
        if kind == "amount":
            row["exact"] = row["bucket"] in ("correct_accepted", "correct_flagged")
        scored[field] = row
    return scored


# ---------------------------------------------------------------- reading a slip

@contextmanager
def with_slip_fields(types: dict):
    """The app's label rules know six fields. For the two a slip also carries, add them for this call only, so the app's own
    label-and-value logic reads all eight. Restored afterwards: the cascade must run on the app's real configuration."""
    from app.config import get_settings
    rules = get_settings().knowledge["images"]["fields"]
    added = {name: {"type": types[name], "title": name, "aliases": []} for name in types if name not in rules}
    rules.update(added)
    try:
        yield
    finally:
        for name in added:
            rules.pop(name, None)


def local_fields(blocks: list, types: dict, *, image_flagged: bool, min_confidence: float) -> dict:
    """What OCR alone reads, by the app's own label rules. Flagged when image-wide unreadable or the block confidence is under the app's threshold."""
    from app.ingest.fields import ocr_fields
    from app.ingest.images import ocr_lines
    with with_slip_fields(types):
        found = ocr_fields(ocr_lines(blocks)) if blocks else {}
    out = {}
    for field in types:
        pair = found.get(field)
        if not pair:
            continue
        low = pair["confidence"] < min_confidence
        flags = (["unreadable_image"] if image_flagged else []) + (["low_ocr_confidence"] if low else [])
        out[field] = {"value": pair["value"], "confidence": round(pair["confidence"], 4), "flagged": bool(flags), "flags": flags}
    return out


class OcrOnly:
    """RapidOCR alone, free and local. No model is involved."""

    def __init__(self, types: dict, ocr=None):
        self.types, self.ocr = types, ocr

    def extract(self, path: Path) -> tuple[dict, int]:
        import numpy as np
        from PIL import Image, ImageFilter
        from app.config import get_settings
        from app.ingest import images
        cfg = get_settings()
        image = Image.open(path).convert("RGB")
        blocks = (self.ocr or images.run_ocr)(image)
        # The app calls an image this flat unreadable (images.py), so every field of it is flagged.
        variance = float(np.var(np.asarray(image.convert("L").filter(ImageFilter.FIND_EDGES))))
        flagged = not blocks or variance < cfg.knowledge["images"]["blur_variance_min"]
        fields = local_fields(blocks, self.types, image_flagged=flagged, min_confidence=cfg.ocr["min_confidence"])
        return {"fields": fields, "image_flags": ["unreadable_image"] if flagged else [], "method": "ocr"}, 0


def cascade_fields(result: dict, record: dict, types: dict, min_confidence: float) -> dict:
    """The per-field outcome of the full cascade, from the extraction row the app stored: the value the app shows, and whether it flagged it."""
    flags = list(result.get("flags", []))
    wide = [flag for flag in flags if flag in IMAGE_WIDE_FLAGS]
    entries = (record.get("compare") or {}).get("fields") or []
    if not entries:
        # The model did not run (or gave no fields): the cascade fell back to OCR text, so the local reader stands in, flagged if the app flagged the image.
        blocks = [(block["bbox"], block["text"], block["conf"]) for block in (record.get("ocr") or {}).get("blocks", [])]
        return local_fields(blocks, types, image_flagged=bool(flags), min_confidence=min_confidence)
    by_name = {}
    for entry in entries:
        by_name.setdefault(squash(entry["field"]), entry)
    out = {}
    for field in types:
        entry = by_name.get(squash(field))
        if entry is None:
            continue
        value = entry.get("selected")
        own = [flag for flag in flags if ":" in flag and squash(flag.split(":", 1)[1]) == squash(field)]
        # A value only the model read carries the "(unverified)" marker in the app when it holds digits.
        unverified = entry["match"] == "vlm_only" and not entry["resolved_by"] and value is not None and any(char.isdigit() for char in str(value))
        all_flags = own + wide + (["unverified"] if unverified else [])
        out[field] = {"value": value, "confidence": entry.get("confidence"), "flagged": bool(all_flags), "flags": all_flags}
    return out


class Cascade:
    """The full pipeline of the app: OCR, then the vision model, then the re-read ladder. Costs VLM quota."""

    def __init__(self, store, types: dict, *, owner_key: str, mode: str, llm=None, ocr=None, quota=None):
        from app.ingest.images import ImageCascade
        self.store, self.types, self.owner_key, self.mode, self.quota = store, types, owner_key, mode, quota
        self.cascade = ImageCascade(store, llm, ocr)

    def vlm_left(self) -> int:
        return self.quota.remaining()["vlm"]

    def extract(self, path: Path) -> tuple[dict, int]:
        from app.config import get_settings
        before = self.vlm_left()
        result = self.cascade.extract(path.read_bytes(), self.owner_key, mode=self.mode, filename=path.name)
        used = max(0, before - self.vlm_left())
        record = self.store.one("extractions", {"extraction_id": result["extraction_id"]}) or {}
        fields = cascade_fields(result, record, self.types, get_settings().ocr["min_confidence"])
        return {"fields": fields, "image_flags": list(result.get("flags", [])), "method": result.get("method"), "cache_hit": bool(result.get("cache_hit"))}, used


# ---------------------------------------------------------------- metrics

def mean(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def summarize(rows: list[dict]) -> dict:
    """Metrics over field results (each a score_image row)."""
    counts = Counter(row["bucket"] for row in rows)
    correct = counts["correct_accepted"] + counts["correct_flagged"]
    wrong = counts["wrong_caught"] + counts["wrong_silent"]
    flagged = counts["correct_flagged"] + counts["wrong_caught"]
    return {
        "fields": len(rows), "accuracy": correct / len(rows) if rows else None, "buckets": {name: counts[name] for name in BUCKETS},
        "silent_wrong": counts["wrong_silent"],
        "flag_precision": counts["wrong_caught"] / flagged if flagged else None,
        "flag_recall": counts["wrong_caught"] / wrong if wrong else None,
        "name_cer": mean([row["cer"] for row in rows if "cer" in row]),
        "amount_exact": mean([float(row["exact"]) for row in rows if "exact" in row]),
    }


def metrics(docs: list[dict]) -> dict:
    """Overall and per degradation, from stored image documents. Skipped and failed images are counted, not scored."""
    done = [doc for doc in docs if doc["status"] == "done"]

    def rows(items: list[dict]) -> list[dict]:
        return [row for doc in items for row in doc["fields"].values()]

    seen = {doc["degradation"] for doc in done}
    degradations = [name for name in DEGRADED_ORDER if name in seen] + sorted(seen - set(DEGRADED_ORDER))
    return {"images": len(done), "skipped_quota": sum(doc["status"] == "skipped_quota" for doc in docs), "errors": sum(doc["status"] == "error" for doc in docs),
            "vlm_calls": sum(doc.get("vlm_calls", 0) for doc in docs), "overall": summarize(rows(done)),
            "by_degradation": {name: {"images": sum(doc["degradation"] == name for doc in done), **summarize(rows([doc for doc in done if doc["degradation"] == name]))} for name in degradations}}


def percent(value: float | None) -> str:
    return " n/a" if value is None else f"{100 * value:4.0f}"


COLUMNS = "acc% caught silent miss   CER amt% prec% rec%"


def row_text(row: dict) -> str:
    buckets = row["buckets"]
    cer_text = "  n/a" if row["name_cer"] is None else f"{row['name_cer']:5.2f}"
    return (f"{percent(row['accuracy'])} {buckets['wrong_caught']:>6} {buckets['wrong_silent']:>6} {buckets['missing']:>4} {cer_text} "
            f"{percent(row['amount_exact'])} {percent(row['flag_precision'])} {percent(row['flag_recall'])}")


def table_lines(by_mode: dict[str, dict]) -> list[str]:
    """One row per degradation with the modes side by side: accuracy, caught (wrong and flagged), silent wrong, missing,
    name CER, amount exact match, flag precision and flag recall."""
    modes = list(by_mode)
    width = len(COLUMNS)
    lines = ["degradation  imgs" + "".join(f" | {mode:<{width}}" for mode in modes), " " * 17 + "".join(f" | {COLUMNS}" for _ in modes)]
    for name in list(dict.fromkeys(name for mode in modes for name in by_mode[mode]["by_degradation"])) + ["ALL"]:
        rows = [by_mode[mode]["overall"] | {"images": by_mode[mode]["images"]} if name == "ALL" else by_mode[mode]["by_degradation"].get(name) for mode in modes]
        line = f"{name:<12} {max((row['images'] for row in rows if row), default=0):>4}"
        for row in rows:
            line += " | " + (row_text(row) if row else " " * width)
        lines.append(line)
    return lines