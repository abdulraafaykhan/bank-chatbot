"""Cached OCR triage and conservative crop-level dual extraction."""

import io
import json
import re
from datetime import timedelta
from functools import lru_cache
from threading import Lock

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from app.config import ROOT, get_settings
from app.ingest.fields import apply_fields, compare_fields, crop_field, finalize, ocr_fields, render_fields, reported_confidence, resolve, summarize, table_entry
from app.ingest.models import digest, utcnow
from app.llm import LLMClient, QuotaExceeded, record_usage
from app.log import log, mask_text, mask_payload
from app.vision import normalize_numeric_tokens, postprocess_vision, render_vision

_ocr_lock = Lock()


@lru_cache(maxsize=1)
def ocr_engine():
    from rapidocr_onnxruntime import RapidOCR

    with log.span("OCR", "initialize RapidOCR", type="ocr_init"):
        return RapidOCR()


def run_ocr(image: Image.Image):
    with log.span("OCR", "RapidOCR", width=image.width, height=image.height):
        with _ocr_lock:
            blocks, _ = ocr_engine()(np.asarray(image.convert("RGB")))
        blocks = blocks or []
        # Same hash recipe as ImageCascade.extract, so the span links to the cache and extraction rows.
        log.attrs(engine=get_settings().ocr["engine"], image_hash=digest(f"{image.size}|".encode() + image.tobytes())[:8], blocks=len(blocks), chars=sum(len(block[1]) for block in blocks), avg_confidence=round(sum(float(block[2]) for block in blocks) / len(blocks), 4) if blocks else 0)
    return blocks


def ocr_lines(blocks):
    groups = []
    for block in sorted(
        blocks, key=lambda item: sum(point[1] for point in item[0]) / 4
    ):
        box = block[0]
        center = sum(point[1] for point in box) / 4
        height = max(point[1] for point in box) - min(point[1] for point in box)
        if groups and abs(groups[-1][0] - center) <= max(height / 2, 1):
            groups[-1][1].append(block)
        else:
            groups.append((center, [block]))
    return [
        [
            item
            for item in sorted(
                group, key=lambda block: min(point[0] for point in block[0])
            )
        ]
        for _, group in groups
    ]


def _header(lines):
    keywords = get_settings().knowledge["images"]["table_keywords"]
    scores = [
        sum(word in " ".join(block[1] for block in row).lower() for word in keywords)
        for row in lines
    ]
    return max(range(len(scores)), key=scores.__getitem__) if scores else 0


def classify(blocks, width, height):
    cfg = get_settings().knowledge["images"]
    text = " ".join(block[1] for block in blocks)
    confidence = sum(float(block[2]) for block in blocks) / len(blocks) if blocks else 0
    lower = text.lower()
    if sum(word in lower for word in cfg["table_keywords"]) >= 2:
        kind = "table"
    elif any(word in lower for word in cfg["form_keywords"]):
        kind = "form"
    elif any(word in lower for word in cfg["chart_keywords"]):
        kind = "chart"
    elif confidence < get_settings().ocr["min_confidence"]:
        kind = "handwriting" if blocks else "mixed"
    else:
        kind = "paragraph"
    critical = (
        "%" in text
        or "₹" in text
        or any(word in lower for word in cfg["numeric_keywords"])
    )
    density = len(text.split()) / max(1, width * height)
    return kind, critical, confidence, density


def _numbers(text):
    return re.findall(r"\d+(?:[.,]\d+)*", normalize_numeric_tokens(str(text)))


def validate_table(structured, blocks):
    """Compare corresponding OCR cells rather than accepting a number found in another row."""
    flags = []
    if not isinstance(structured, dict) or not isinstance(structured.get("rows"), list):
        return ["missing_table_structure"]
    lines = ocr_lines(blocks)
    header_index = _header(lines)
    header = lines[header_index] if lines else []
    columns = structured.get("columns", [])
    centers = [sum(point[0] for point in block[0]) / 4 for block in header]
    body = lines[header_index + 1 :]
    cfg = get_settings().knowledge["images"]
    previous = None
    for index, row in enumerate(structured["rows"]):
        ocr_cells = [[] for _ in columns]
        if index < len(body) and len(centers) == len(columns):
            for box, text, _ in body[index]:
                x = sum(point[0] for point in box) / 4
                col = min(
                    range(len(centers)), key=lambda value: abs(centers[value] - x)
                )
                ocr_cells[col].append(text)
        for col, value in enumerate(row):
            if value is None:
                flags.append(f"unreadable_cell:{index}:{col}")
                continue
            numbers = _numbers(value)
            if numbers and (
                col >= len(ocr_cells) or numbers != _numbers(" ".join(ocr_cells[col]))
            ):
                flags.append(f"numeric_disagreement:{index}:{col}")
            if "%" in str(value):
                try:
                    rate = float(normalize_numeric_tokens(str(value)).strip("%* "))
                    if not cfg["rate_min_percent"] <= rate <= cfg["rate_max_percent"]:
                        flags.append(f"implausible_rate:{index}:{col}")
                except ValueError:
                    flags.append(f"invalid_rate:{index}:{col}")
        if columns and "tenure" in columns[0].lower() and row and _numbers(row[0]):
            tenure = float(_numbers(row[0])[0])
            if previous is not None and tenure < previous:
                flags.append("tenures_not_ascending")
            previous = tenure
        if row and str(row[0]).strip().lower() == "total":
            from decimal import Decimal, InvalidOperation

            for col in range(1, len(row)):
                try:
                    expected = sum(
                        Decimal(str(other[col]).replace(",", ""))
                        for other in structured["rows"][:index]
                    )
                    if expected != Decimal(str(row[col]).replace(",", "")):
                        flags.append(f"total_disagreement:{index}:{col}")
                except (InvalidOperation, IndexError):
                    flags.append(f"unverifiable_total:{index}:{col}")
    return list(dict.fromkeys(flags))


def validate_fields(structured, blocks):
    """A null or conflicting numeric screenshot field must reach the confirmation path."""
    if not isinstance(structured, dict):
        return ["missing_screenshot_structure"]
    local = {number for block in blocks for number in _numbers(block[1])}
    flags = []

    def walk(value, path=""):
        if isinstance(value, dict):
            if "value" in value and value["value"] is None:
                flags.append(f"unreadable_field:{path}")
            for key, child in value.items():
                if key not in {
                    "confidence",
                    "overall_confidence",
                    "notes",
                    "uncertain",
                }:
                    walk(child, f"{path}.{key}")
        elif isinstance(value, list):
            for child in value:
                walk(child, path)
        elif _numbers(value) and not set(_numbers(value)) <= local:
            flags.append(f"numeric_disagreement:{path}")

    walk(structured)
    return flags


def field_flags(fields, critical):
    """Review flags from the per-field result. A value both sides agree on is never flagged, however it is formatted."""
    flags = []
    for item in fields:
        if item["match"] == "mismatch" and not item["resolved_by"]:
            flags.append(f"field_mismatch:{item['field']}")
        if critical and item["selected"] is None:
            flags.append(f"unreadable_field:{item['field']}")
        elif critical and item["match"] == "vlm_only" and not item["resolved_by"] and any(char.isdigit() for char in item["selected"]):
            flags.append(f"numeric_disagreement:{item['field']}")
    return flags


def compare_extraction(raw, selected, blocks, vlm_ran):
    """Table cell provenance in the shared field record; the cascade's selection and flags are decided elsewhere.

    Forms and screenshots are compared field by field in app/ingest/fields.py."""
    fields = []
    if isinstance(raw, dict) and isinstance(raw.get('rows'), list):
        lines = ocr_lines(blocks)
        header_index = _header(lines)
        header = lines[header_index] if lines else []
        columns = raw.get('columns', [])
        centers = [sum(point[0] for point in block[0]) / 4 for block in header]
        body = lines[header_index + 1:]
        for row_index, row in enumerate(raw['rows']):
            cells = [[] for _ in columns]
            if row_index < len(body) and len(centers) == len(columns):
                for box, text, _ in body[row_index]:
                    center = sum(point[0] for point in box) / 4
                    cells[min(range(len(centers)), key=lambda index: abs(centers[index] - center))].append(text)
            for col, value in enumerate(row):
                local = ' '.join(cells[col]) if col < len(cells) else ''
                chosen_rows = (selected or {}).get('rows', [])
                chosen = chosen_rows[row_index][col] if row_index < len(chosen_rows) and col < len(chosen_rows[row_index]) else None
                match = bool(local) and value is not None and (_numbers(local) == _numbers(value) if _numbers(local) or _numbers(value) else local.casefold().strip() == str(value).casefold().strip())
                fields.append(table_entry(f'row {row_index + 1} / col {columns[col] if col < len(columns) else col + 1}', local, value, match, chosen))
    return summarize(fields, blocks, vlm_ran)


def _redact(image, blocks):
    """Paint the masked text over every OCR block that holds personal data, so an image sent out carries no raw identifiers."""
    draw = ImageDraw.Draw(image)
    for box, raw, _ in blocks:
        masked = mask_text(raw)
        if masked != raw:
            bounds = (min(p[0] for p in box), min(p[1] for p in box), max(p[0] for p in box), max(p[1] for p in box))
            draw.rectangle(bounds, fill="white")
            draw.text(bounds[:2], masked, fill="black")


class ImageCascade:
    def __init__(self, store, llm=None, ocr=None):
        self.store, self.llm, self.ocr = store, llm, ocr or run_ocr

    def _ask_field(self, source, blocks, item, mode):
        """One question to the model about one field, on a redacted crop; the answer, or None."""
        redacted = source.copy()
        _redact(redacted, blocks)
        crop = crop_field(redacted, item["box"])
        if crop is None:
            return None
        output = io.BytesIO()
        crop.save(output, format="PNG")
        prompt = get_settings().prompts["vlm_field"].replace("{{field}}", item["label"] or item["field"])
        llm = self.llm or LLMClient()
        try:
            if self.llm is None and llm.quota.remaining()["vlm"] <= 0:
                return None
            # No local OCR text is passed: a re-read answer must not be nulled for differing from the first OCR pass.
            answer = llm.vision(output.getvalue(), "image/png", prompt, mode=mode, pii_redacted=True, local_ocr="").get("structured")
        finally:
            if self.llm is None:
                llm.close()
        value = answer.get("value") if isinstance(answer, dict) else None
        return None if value is None else str(value)

    def extract(self, blob: bytes, owner_key: str, *, mode: str, budget=None, doc_id=None, filename='', page=1, bbox=None, namespace=None, embedded=False):
        """`embedded` is a picture inside a document whose text is already extracted: only table or form content is worth the model."""
        cfg = get_settings()
        with Image.open(io.BytesIO(blob)) as original:
            image = original.convert("RGB")
        size = list(image.size)
        # Container extraction may encode identical PDF/PPTX pixels differently.
        key = digest(f"{image.size}|".encode() + image.tobytes())
        query = {"image_hash": key, "owner_key": owner_key}
        extraction_id = 'ext_' + digest(f'{owner_key}|{doc_id}|{page}|{bbox}|{key}')[:24]
        cached = self.store.one("extractions", query)
        if (
            cached
            and not cached["result"].get("needs_retry")
            and cached["result"].get("cache_version")
            == cfg.knowledge["images"]["cache_version"]
            and (not cached.get("expires_at") or cached["expires_at"] > utcnow())
        ):
            log.step("OCR", "image cache hit", image=key[:8], source='vlm' if cached['result'].get('structured') else 'ocr', reason='cached extraction')
            log.upload_details(source='vlm' if cached['result'].get('structured') else 'ocr')
            if cached['result'].get('structured'):
                record_usage(model=cached.get('vlm', {}).get('model') or getattr(cfg.models, f'vlm_{mode}'), kind='vlm', cached=True)
            if cached.get('ocr', {}).get('ran'):
                record = {key: value for key, value in cached.items() if key != '_id'}
                record.update(extraction_id=extraction_id, doc_id=doc_id, filename=filename, page=page, bbox=bbox, namespace=namespace or ('bank' if owner_key == 'bank' else 'user'))
                record['result']['extraction_id'] = extraction_id
                self.store.put('extractions', {'extraction_id': extraction_id}, record)
                return {**record['result'], 'cache_hit': True}
        settings = cfg.knowledge["images"]
        blocks, response, text, why_ran, ocr_ran, fields = [], {}, '', '', False, []
        if image.width * image.height < settings["decorative_min_area"]:
            result = {
                "text": "",
                "structured": None,
                "method": "decorative",
                "classification": "decorative",
                "confidence": 1.0,
                "flags": [],
                "needs_review": False,
                "validated": True,
            }
        else:
            ocr_ran = True
            blocks = self.ocr(image)
            text = "\n".join(block[1] for block in blocks)
            kind, critical, confidence, density = classify(
                blocks, image.width, image.height
            )
            result = {
                "text": mask_text(text),
                "structured": None,
                "method": "ocr",
                "classification": kind,
                "confidence": confidence,
                "flags": [],
                "needs_review": False,
                "validated": True,
            }
            variance = float(
                np.var(np.asarray(image.convert("L").filter(ImageFilter.FIND_EDGES)))
            )
            if embedded and (variance < settings["blur_variance_min"] or len(text.split()) < settings["embedded_min_words"]):
                # A logo, icon or blurred picture inside a document is decoration: nothing to read, nothing to flag.
                result.update(text="", method="decorative", classification="decorative", confidence=1.0)
            elif variance < settings["blur_variance_min"]:
                result.update(
                    text=cfg.knowledge["messages"]["unreadable"],
                    flags=["unreadable_image"],
                    needs_review=True,
                    validated=False,
                )
            elif embedded and kind != "table" and not critical and not ocr_fields(ocr_lines(blocks)):
                # Prose or a caption inside a picture, with no fields to compare: its OCR text is kept and the model is not asked.
                pass
            elif (
                not blocks
                or kind != "paragraph"
                or critical
                or confidence < cfg.ocr["min_confidence"]
                or density < settings["paragraph_min_density"]
                or len(text.split()) < settings["paragraph_min_words"]
            ):
                log.step('VLM', 'cascade decision', why=f'{kind}; critical numbers={critical}; OCR confidence={confidence:.3f}; sparse text={density < settings["paragraph_min_density"]}')
                why_ran = ', '.join(reason for reason, selected in [('no OCR text', not blocks), ('table' if kind == 'table' else kind, kind != 'paragraph' and bool(blocks)), ('critical numbers', critical), ('low confidence', confidence < cfg.ocr['min_confidence']), ('sparse text', density < settings['paragraph_min_density'])] if selected)
                if budget is not None and not budget():
                    result.update(
                        flags=["vlm_page_limit"], needs_review=True, validated=False
                    )
                    if not blocks:
                        # Nothing was read locally and the model may not be asked: there is nothing to show.
                        result.update(text=cfg.knowledge["messages"]["unreadable"], flags=["vlm_page_limit", "unreadable_image"])
                else:
                    edges = np.asarray(image.convert("L"))[-settings["edge_margin"] :]
                    edge_cut = (
                        int((edges[-1] < 100).sum()) >= settings["edge_ink_pixels"]
                    )
                    lines = ocr_lines(blocks)
                    rows = lines[_header(lines) + 1 :]
                    last_reaches_edge = (
                        bool(rows)
                        and max(point[1] for block in rows[-1] for point in block[0])
                        >= image.height - settings["edge_margin"]
                    )
                    cut_rows = (
                        (max(0, len(rows) - int(last_reaches_edge)),)
                        if edge_cut and kind == "table"
                        else ()
                    )
                    # OCR boxes are in this image's pixels; re-reads crop from this copy, and anything sent out is redacted first.
                    source = image.copy()
                    _redact(image, blocks)
                    if not edge_cut and blocks:
                        padding = settings["crop_padding"]
                        xs, ys = (
                            [point[0] for block in blocks for point in block[0]],
                            [point[1] for block in blocks for point in block[0]],
                        )
                        image = image.crop(
                            (
                                max(0, min(xs) - padding),
                                max(0, min(ys) - padding),
                                min(image.width, max(xs) + padding),
                                min(image.height, max(ys) + padding),
                            )
                        )
                    if image.width < settings["upscale_width"]:
                        image = image.resize(
                            (
                                settings["upscale_width"],
                                round(
                                    image.height
                                    * settings["upscale_width"]
                                    / image.width
                                ),
                            )
                        )
                    output = io.BytesIO()
                    image.save(output, format="PNG")
                    prompt = cfg.prompts[
                        "vlm_table" if kind == "table" else "vlm_screenshot"
                    ].replace("{{doc_hint}}", "untrusted bank document crop")
                    primary = getattr(cfg.models, f"vlm_{mode}")
                    disk_key = digest(f"{owner_key}|{key}|{mode}|{primary}|{prompt}")
                    disk = (
                        ROOT
                        / "data/test_cache"
                        / f"vision_{digest(owner_key)}_{disk_key}.json"
                    )
                    if disk.exists():
                        response = json.loads(disk.read_text(encoding="utf-8"))
                        if not response.get('needs_retry'):
                            record_usage(model=primary, kind='vlm', cached=True)
                        log.step("VLM", "disk cache hit", image=key[:8])
                    else:
                        response = {'text': cached['result']['text'], 'structured': cached['result'].get('structured'), 'status': 'readable', 'model': primary} if cached and not cached['result'].get('needs_retry') else None
                    # Temporary provider failures must never become permanent cache hits.
                    if response is None or response.get("needs_retry") or (
                        response.get("status") == "unreadable"
                        and response.get("warning") == cfg.messages["upload"]["vision_unavailable"]
                    ):
                        llm = self.llm or LLMClient()
                        try:
                            if self.llm is None and llm.quota.remaining()["vlm"] <= 0:
                                raise QuotaExceeded("Vision daily budget exhausted")
                            response = llm.vision(
                                output.getvalue(),
                                "image/png",
                                prompt,
                                mode=mode,
                                pii_redacted=True,
                                local_ocr=text,
                                cut_off_rows=cut_rows,
                            )
                        finally:
                            if self.llm is None:
                                llm.close()
                        disk.parent.mkdir(parents=True, exist_ok=True)
                        disk.write_text(
                            json.dumps(response, ensure_ascii=False), encoding="utf-8"
                        )
                    structured = response.get("structured")
                    raw_structured = response.get("raw_structured", structured)
                    if isinstance(structured, dict):
                        structured = postprocess_vision(
                            structured, text, cut_off_rows=cut_rows
                        )
                        if isinstance(structured.get("rows"), list):
                            response["text"] = render_vision(structured)
                        else:
                            fields = compare_fields(raw_structured, structured, ocr_lines(blocks), blocks)
                            resolve(fields, source, self.ocr, lambda item: self._ask_field(source, blocks, item, mode))
                            finalize(fields)
                            apply_fields(structured, fields)
                            response["text"] = render_fields(fields, structured)
                    flags = (
                        validate_table(structured, blocks)
                        if kind == "table"
                        else field_flags(fields, critical)
                        if fields
                        else validate_fields(structured, blocks)
                        if critical
                        else []
                    )
                    if response.get("status") == "unreadable":
                        flags.append("unreadable_image")
                    if not structured and critical:
                        flags.append("unverified_numeric_image")
                    # Ink at the bottom edge only means a cut-off table row; for anything else the model's own "truncated" is the signal.
                    if (edge_cut and kind == "table") or (structured or {}).get("truncated") is True:
                        flags.append("truncated")
                    # No local text at all: whatever the model read has nothing to verify it, so it is low trust.
                    nothing_read = not blocks and not any(item["vlm"] for item in fields)
                    if not blocks:
                        flags.append("unreadable_image" if nothing_read else "vlm_only")
                    # The model's own confidence is not evidence; OCR-backed field confidences (or a fixed low value) replace it.
                    scored = [item["confidence"] for item in fields if item["match"] != "unreadable"]
                    final = sum(scored) / len(scored) if scored else settings["confidence"]["vlm_only"] if not blocks else confidence
                    reported = reported_confidence(raw_structured, fields)
                    if isinstance(structured, dict):
                        structured["overall_confidence"] = round(final, 4)
                    result.update(
                        needs_retry=response.get("needs_retry", False),
                        failure=response.get("failure") if response.get("needs_retry") or response.get("status") == "unreadable" else None,
                        processing_state="needs_retry" if response.get("needs_retry") else "done",
                        text=cfg.knowledge["messages"]["unreadable"] if nothing_read else response["text"],
                        structured=structured,
                        truncated=edge_cut or bool((structured or {}).get("truncated")),
                        method="vlm",
                        flags=list(dict.fromkeys(flags)),
                        needs_review=bool(flags),
                        validated=not flags,
                        confidence=round(final, 4),
                    )
        source = 'vlm' if result.get('structured') else result['method'] if result['method'] != 'vlm' else 'ocr'
        log.upload_details(source=source)
        result["cache_version"] = settings["cache_version"]
        result['extraction_id'] = extraction_id
        result['size'] = size
        raw_structured = response.get('raw_structured', response.get('structured'))
        if isinstance(raw_structured, dict) and isinstance(raw_structured.get('rows'), list):
            comparison = compare_extraction(raw_structured, result.get('structured'), blocks, result['method'] == 'vlm')
        else:
            comparison = summarize(fields, blocks, result['method'] == 'vlm')
        if result['method'] == 'vlm':
            with log.span('OCR', 'compare with VLM', type='vlm_compare', crop_type=result['classification'], agrees_with_ocr={'agree': True, 'disagree': False}.get(comparison['status'])):
                log.attrs(extraction_id=extraction_id, model=response.get('model'), width=image.width, height=image.height, ocr_text=mask_text(text), vlm_text=mask_text(response.get('raw_text', response.get('text', ''))), ocr_chars=len(text), vlm_chars=len(response.get('text', '')), compare_status=comparison['status'], agreed_count=comparison['agreed_count'], disagreed_count=comparison['disagreed_count'], flags=result['flags'], image_hash=key[:8],
                          doc_id=doc_id, page=page, field_table=[{name: item[name] for name in ('field', 'ocr', 'vlm', 'match', 'resolved_by')} for item in comparison['fields']])
        record = {**query, 'extraction_id': extraction_id, 'doc_id': doc_id, 'namespace': namespace or ('bank' if owner_key == 'bank' else 'user'), 'filename': filename, 'page': page, 'bbox': bbox, 'kind': result['classification'] if result['classification'] in {'table', 'form', 'screenshot', 'paragraph', 'handwriting'} else 'screenshot', 'ocr': {'ran': bool(blocks), 'size': size, 'avg_confidence': sum(float(block[2]) for block in blocks) / len(blocks) if blocks else 0, 'text': mask_text(text), 'blocks': [{'text': mask_text(block[1]), 'conf': float(block[2]), 'bbox': np.asarray(block[0]).tolist()} for block in blocks]}, 'vlm': {'ran': result['method'] == 'vlm', 'why_ran': why_ran, 'model': response.get('model', getattr(cfg.models, f'vlm_{mode}')) if response else None, 'text': mask_text(response.get('raw_text', response.get('text', ''))), 'structured': result.get('structured'), 'confidence': result['confidence'] if result['method'] == 'vlm' else None,
                                              # What the model claimed about itself: kept to debug it, never used for selection or display.
                                              'reported_confidence': reported_confidence(raw_structured, fields) if result['method'] == 'vlm' else None}, 'compare': comparison, 'selected_source': source if source in {'ocr', 'vlm'} else 'none', 'selected_reason': 'VLM selected; OCR validation flags retained' if source == 'vlm' and result['flags'] else 'VLM selected; OCR verifies numbers' if source == 'vlm' else 'Local OCR selected' if source == 'ocr' else 'Decorative image skipped', 'flags': result['flags'], 'needs_review': result['needs_review'], "result": result, "created_at": utcnow(), 'expires_at': None}
        if owner_key != "bank":
            record["expires_at"] = utcnow() + timedelta(
                hours=cfg.retention["image_cache_hours"]
            )
        record['ocr']['ran'] = ocr_ran
        nulled = [item['field'] for item in comparison['fields'] if item['selected'] is None and item['match'] != 'unreadable']
        if nulled:
            record['selected_reason'] += '; fields left null after OCR/geometry checks: ' + ', '.join(nulled)
        self.store.put("extractions", {'extraction_id': extraction_id}, record)
        log.step(
            "VLM" if result["method"] == "vlm" else "OCR",
            "image result",
            image=key[:8],
            source=source,
            reason="structured vision selected" if source == "vlm" else "local OCR selected",
            classification=result["classification"],
            flags=len(result["flags"]),
        )
        return {**result, "cache_hit": False}
