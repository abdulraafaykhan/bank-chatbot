"""Per-field OCR/VLM comparison for forms and screenshots.

OCR blocks become label/value pairs by position, both sides are normalised by field type, and a mismatch goes up a
ladder (zoomed local re-read, then one single-field VLM question) before it is flagged. Wording and limits are in
config/knowledge.yaml (images.*); app/ingest/images.py decides when this runs.
"""

import re
from datetime import datetime
from decimal import Decimal

from app.config import get_settings
from app.log import log, mask_payload, mask_text
from app.money import rupees_to_paise
from app.vision import normalize_numeric_tokens


def _rules():
    return get_settings().knowledge["images"]


# --------------------------------------------------------------------------- labels

def _squash(text):
    return " ".join(re.sub(r"[^0-9a-z]+", " ", str(text).casefold()).split())


def canonical(name):
    """The configured field a VLM key or an OCR label stands for, or None."""
    key = _squash(name)
    return next((field for field, spec in _rules()["fields"].items() if key in {_squash(field), *map(_squash, spec["aliases"])}), None)


def _label_patterns():
    # Longest alias first, so "payment amount" wins over "amount"; letters may not follow ("dated" is not "date").
    pairs = sorted(((alias, field) for field, spec in _rules()["fields"].items() for alias in (field, *spec["aliases"])), key=lambda pair: -len(_squash(pair[0])))
    return [(re.compile(r"^\W*" + r"[\W_]*".join(map(re.escape, _squash(alias).split())) + r"(?![a-z])", re.I), field) for alias, field in pairs]


def _union(boxes):
    points = [point for box in boxes for point in box]
    xs, ys = [point[0] for point in points], [point[1] for point in points]
    return [min(xs), min(ys), max(xs), max(ys)]


def ocr_fields(lines):
    """{field: {label, value, confidence, box}}: the value follows the label in its own block, or sits to its right on the same line."""
    patterns, found = _label_patterns(), {}

    def label_of(block):
        text = str(block[1]).strip()
        return next(((match, field) for pattern, field in patterns if (match := pattern.match(text))), (None, None))

    for line in lines:
        for index, block in enumerate(line):
            match, field = label_of(block)
            if not field or field in found:
                continue
            text = str(block[1]).strip()
            rest = text[match.end():].lstrip(" \t:=-–—.")
            boxes, parts, scores = [block[0]], [rest] if rest else [], [float(block[2])]
            if not rest:
                boxes, scores = [], []
                for follower in line[index + 1:]:
                    if label_of(follower)[1]:
                        break
                    parts.append(str(follower[1]).strip())
                    boxes.append(follower[0])
                    scores.append(float(follower[2]))
            if parts:
                found[field] = {"label": text[: match.end()].strip(" :"), "value": " ".join(parts).strip(), "confidence": sum(scores) / len(scores), "box": _union(boxes)}
    return found


# --------------------------------------------------------------------------- normalisation

def _amount(text):
    cleaned = normalize_numeric_tokens(text)
    match = re.search(r"\d[\d,]*(?:\.\d+)?", cleaned)
    if not match:
        return None
    number = match.group().replace(",", "")
    return f"{Decimal(number).normalize():f}%" if "%" in cleaned else f"paise:{rupees_to_paise(number)}"


def _date(text):
    cleaned = re.sub(r"\b\d{1,2}:\d{2}(?::\d{2})?\s*(?:am|pm)?", " ", text, flags=re.I)
    cleaned = " ".join(re.sub(r",|\bat\b", " ", cleaned, flags=re.I).split())
    for pattern in _rules()["date_formats"]:
        try:
            return datetime.strptime(cleaned, pattern).date().isoformat()
        except ValueError:
            continue
    return None


def normalize(kind, value):
    """A comparable form of a value: paise for amounts, ISO for dates, letters and digits only (with confusables folded) for ids."""
    text = "" if value is None else str(value).strip()
    if not text:
        return None
    if kind == "amount" and (amount := _amount(text)):
        return amount
    if kind == "date" and (day := _date(text)):
        return day
    if kind == "id":
        return re.sub(r"[^0-9a-z]", "", text.casefold()).translate(str.maketrans(_rules()["confusables"])) or None
    return " ".join(text.casefold().split())


def _contains(kind, text, target):
    if kind == "amount":
        return any(_amount(token) == target for token in re.findall(r"\d[\d,]*(?:\.\d+)?\s*%?", normalize_numeric_tokens(text)))
    seen = normalize(kind, text) or ""
    return seen == target or (kind != "date" and target in seen)


def confirms(kind, text, ocr_value, vlm_value):
    """Which side a re-read text supports ('ocr', 'vlm' or None); an exact match beats a substring match."""
    seen = normalize(kind, text)
    targets = {"ocr": normalize(kind, ocr_value), "vlm": normalize(kind, vlm_value)}
    hits = [side for side, target in targets.items() if target and _contains(kind, text, target)]
    if len(hits) == 2:
        exact = [side for side in hits if seen == targets[side]]
        return exact[0] if len(exact) == 1 else None
    return hits[0] if hits else None


# --------------------------------------------------------------------------- compare

def _present(value):
    return None if value is None or not str(value).strip() else str(value).strip()


def vlm_leaves(raw):
    """Every field the model reported as {path, value, reported}; its own confidence is kept only to be stored for debugging."""
    skip, leaves = set(_rules()["skip_keys"]), []

    def visit(item, path):
        if isinstance(item, dict):
            if "value" in item and not isinstance(item["value"], (dict, list)):
                leaves.append({"path": path, "value": item["value"], "reported": item.get("confidence")})
                return
            for key, child in item.items():
                if key not in skip:
                    visit(child, path + (key,))
        elif isinstance(item, list):
            for index, child in enumerate(item):
                visit(child, path + (index,))
        elif not isinstance(item, bool):
            leaves.append({"path": path, "value": item, "reported": None})

    if isinstance(raw, dict):
        visit(raw, ())
    return [leaf for leaf in leaves if leaf["path"]]


def _label(path):
    text = " / ".join(str(part + 1) if isinstance(part, int) else str(part).replace("_", " ") for part in path)
    return text[:1].upper() + text[1:]


def _get(structured, path):
    for part in path[:-1]:
        structured = structured[part]
    leaf = structured[path[-1]]
    return leaf.get("value") if isinstance(leaf, dict) else leaf


def _set(structured, path, value, confidence):
    for part in path[:-1]:
        structured = structured[part]
    leaf = structured[path[-1]]
    if isinstance(leaf, dict):
        leaf["value"], leaf["confidence"] = value, confidence
    else:
        structured[path[-1]] = value


def _find(kind, value, blocks):
    """The OCR block that holds this value anywhere on the image (for a field whose label OCR did not read)."""
    target = normalize(kind, value)
    for block in blocks:
        if target and _contains(kind, str(block[1]), target):
            return {"value": str(block[1]).strip(), "confidence": float(block[2]), "box": _union([block[0]])}
    return None


def _entry(field, label, kind, ocr, vlm, *, box=None, confidence=0.0, path=None, selected=None, reported=None):
    ours, theirs = normalize(kind, ocr), normalize(kind, vlm)
    if ours and theirs:
        match = "match" if ours == theirs else "mismatch"
    else:
        match = "ocr_only" if ours else "vlm_only" if theirs else "unreadable"
    return {"field": field, "label": label, "type": kind, "ocr": _present(ocr), "vlm": _present(vlm), "match": match, "resolved_by": None, "selected": selected,
            "box": box, "ocr_confidence": confidence, "reread_confidence": None, "confidence": 0.0, "path": path, "reported": reported}


def compare_fields(raw, structured, lines, blocks):
    """One entry per field: match, mismatch, ocr_only or vlm_only (unreadable when neither side has a value)."""
    rules, pairs, used, entries = _rules(), ocr_fields(lines), set(), []
    for leaf in vlm_leaves(raw):
        key = next((part for part in reversed(leaf["path"]) if isinstance(part, str)), "")
        name = canonical(key)
        kind = rules["fields"][name]["type"] if name else rules["default_type"]
        pair = pairs.get(name) if name and name not in used else None
        vlm = _present(leaf["value"])
        found = pair or (vlm and _find(kind, vlm, blocks)) or None
        if pair:
            used.add(name)
        entry = _entry(name or _label(leaf["path"]), pair["label"] if pair else _label(leaf["path"]), kind, found["value"] if found else None, vlm,
                       box=found["box"] if found else None, confidence=found["confidence"] if found else 0.0, path=leaf["path"], selected=_present(_get(structured, leaf["path"])), reported=leaf["reported"])
        if found and not pair:
            # Found by value, not by label: containment on the image is the agreement.
            entry["match"] = "match"
        if entry["match"] == "ocr_only":
            # The model left this field empty although OCR read it; the OCR value stands in.
            entry["selected"] = entry["ocr"]
        entries.append(entry)
    for name, pair in pairs.items():
        if name not in used:
            entries.append(_entry(name, pair["label"], rules["fields"][name]["type"], pair["value"], None, box=pair["box"], confidence=pair["confidence"], selected=pair["value"]))
    return entries


def table_entry(path, ocr, vlm, matched, chosen):
    """A table cell in the same record shape; table selection and flags are decided elsewhere and stay as they were."""
    entry = _entry(path, path, "text", ocr, vlm, selected=chosen)
    if entry["match"] in {"match", "mismatch"}:
        entry["match"] = "match" if matched else "mismatch"
    return entry


# --------------------------------------------------------------------------- the re-read ladder

def crop_field(image, box):
    """The field's OCR box plus padding, enlarged when small, so a second look sees it larger."""
    rules = _rules()["reread"]
    pad = rules["padding"]
    crop = image.crop((max(0, int(box[0] - pad)), max(0, int(box[1] - pad)), min(image.width, int(box[2] + pad)), min(image.height, int(box[3] + pad))))
    if crop.width < 1 or crop.height < 1:
        return None
    if crop.width < rules["upscale_width"]:
        crop = crop.resize((rules["upscale_width"], round(crop.height * rules["upscale_width"] / crop.width)))
    return crop


def _settle(item, side, by, confidence):
    item["resolved_by"], item["selected"], item["reread_confidence"] = by, item[side], confidence
    log.step("OCR", "field resolved", field=item["field"], resolved_by=by, side=side, value=mask_text(item["selected"] or ""))


def resolve(fields, source, ocr, ask):
    """Re-read each mismatching field with local OCR on a zoomed crop; if that settles nothing, ask the model about that one field.

    Settled fields get resolved_by and a selected value; the rest stay mismatches and are flagged by the caller."""
    rules, asked = _rules()["reread"], 0
    for item in [field for field in fields if field["match"] == "mismatch"][: rules["max_fields"]]:
        crop = crop_field(source, item["box"]) if item["box"] else None
        if crop is not None:
            with log.span("OCR", "re-read field", type="ocr_reread", field=item["field"]):
                blocks = ocr(crop)
                text = " ".join(str(block[1]) for block in blocks)
                side = confirms(item["type"], text, item["ocr"], item["vlm"])
                log.attrs(reread_text=mask_text(text), confirms=side)
            if side:
                _settle(item, side, "reread", sum(float(block[2]) for block in blocks) / len(blocks))
                continue
        if ask is not None and asked < rules["vlm_single_max"]:
            asked += 1
            with log.span("VLM", "single field question", type="vlm_field", field=item["field"]):
                answer = ask(item)
                # Only an answer that moves to the OCR value is new evidence; the model repeating itself is not.
                side = "ocr" if answer is not None and normalize(item["type"], answer) == normalize(item["type"], item["ocr"]) else None
                log.attrs(answered=answer is not None, confirms=side)
            if side:
                _settle(item, side, "vlm_single", None)
                continue
        log.step("OCR", "field flagged for review", field=item["field"], ocr=mask_text(item["ocr"] or ""), vlm=mask_text(item["vlm"] or ""), why="the re-read ladder did not settle it")


def finalize(fields):
    """Field confidence comes from OCR, never from the model: lower when only the model, or neither side, vouches for the value."""
    rules = _rules()["confidence"]
    for item in fields:
        if item["resolved_by"] == "reread":
            score = item["reread_confidence"]
        elif item["resolved_by"] or item["match"] == "vlm_only":
            score = rules["vlm_only"]
        elif item["match"] in {"match", "ocr_only"}:
            score = item["ocr_confidence"]
        else:
            score = rules["mismatch"] if item["match"] == "mismatch" else 0.0
        item["confidence"] = round(score, 4)


def apply_fields(structured, fields):
    """Write resolved and OCR-filled values into the structure, and replace the model's own confidences with ours."""
    for item in fields:
        if item["path"] is None:
            continue
        changed = item["resolved_by"] or item["match"] == "ocr_only"
        _set(structured, item["path"], mask_text(item["selected"]) if changed and item["selected"] is not None else _get(structured, item["path"]), item["confidence"])
    scored = [item["confidence"] for item in fields if item["match"] != "unreadable"]
    if scored:
        structured["overall_confidence"] = round(sum(scored) / len(scored), 4)


def reported_confidence(raw, fields):
    """What the model said about itself; stored for debugging only, never used."""
    return {"overall": raw.get("overall_confidence") if isinstance(raw, dict) else None, "fields": {item["field"]: item["reported"] for item in fields if item["reported"] is not None}}


# --------------------------------------------------------------------------- output

def render_fields(fields, structured):
    """"Label: value" lines for a chunk. Numbers only the model vouches for carry the unverified marker; unread fields say so."""
    rules, lines = _rules(), []
    for item in fields:
        title = rules["fields"][item["field"]]["title"] if item["field"] in rules["fields"] else item["label"]
        value = item["selected"]
        if value is None:
            lines.append(f"{title}: {rules['unreadable_marker']}")
        else:
            unverified = item["match"] == "vlm_only" and not item["resolved_by"] and any(char.isdigit() for char in value)
            lines.append(f"{title}: {value}{rules['unverified_marker'] if unverified else ''}")
    notes = structured.get("notes") if isinstance(structured, dict) else None
    lines += [f"{rules['note_label']}: {note}" for note in (notes if isinstance(notes, list) else [notes] if notes else [])]
    return "\n".join(lines)


def summarize(fields, blocks, vlm_ran):
    """The stored comparison. 'disagree' only when a normalised value still differs after the re-read ladder."""
    counted = [item for item in fields if item["match"] != "unreadable"]
    unresolved = [item for item in counted if item["match"] == "mismatch" and not item["resolved_by"]]
    agreed = [item for item in counted if item["match"] == "match" or item["resolved_by"]]
    sides = {item["match"] for item in counted}
    if not counted:
        status = "vlm_only" if vlm_ran and not blocks else "ocr_only" if blocks and not vlm_ran else "not_compared"
    elif unresolved:
        status = "disagree"
    elif agreed:
        status = "agree"
    else:
        status = "vlm_only" if sides == {"vlm_only"} else "ocr_only" if sides == {"ocr_only"} else "not_compared"
    public = [{"field": item["field"], "label": mask_text(item["label"] or ""), "type": item["type"], "ocr": mask_text(item["ocr"]) if item["ocr"] else None, "vlm": mask_payload(item["vlm"]),
               "match": item["match"], "resolved_by": item["resolved_by"], "selected": mask_payload(item["selected"]), "confidence": item["confidence"], "box": item.get("box")} for item in fields]
    return {"status": status, "agreed_count": len(agreed), "disagreed_count": len(unresolved), "resolved_count": sum(bool(item["resolved_by"]) for item in counted), "fields": public}
