"""Dashboard queries about files: the documents the system worked on, how well they were read, and where retrieved chunks came from.

Same conventions as app/obs_queries.py (a store and Filters in, plain JSON out, capped rows). Previews themselves are served by
app/previews.py; this module only describes them. Texts shown here are the masked ones stored with the document and the trace.
"""

import re

from app import locations, previews
from app.config import get_settings
from app.log import mask_text
from app.obs_queries import Filters, Query, attrs, iso, offset_page, at


def _pages_with_flags(row: dict) -> int:
    return sum(bool(page.get("flags")) for page in row.get("pages", []))


def _document_row(row: dict) -> dict:
    pages = row.get("pages", [])
    confidence = [page["ocr_summary"]["avg_confidence"] for page in pages if (page.get("ocr_summary") or {}).get("avg_confidence") is not None]
    return {"doc_id": row["doc_id"], "name": row["name"], "type": row["type"], "owner": row["owner"], "session_id": row.get("session_id"), "status": row.get("status"),
            "status_reason": row.get("status_reason", []), "pages": len(pages), "flagged_pages": _pages_with_flags(row), "chunks": row.get("counts", {}).get("chunks", 0), "size": row.get("size"),
            "avg_confidence": round(sum(confidence) / len(confidence), 4) if confidence else None, "preview": row.get("preview"), "preview_kind": previews.kind_of(row["type"]),
            "created_at": iso(row.get("created_at")), "expires_at": iso(row.get("expires_at")), "seeded": bool(row.get("seeded"))}


def documents(store, f: Filters, owner: str | None = None, file_type: str | None = None) -> dict:
    """{meta, items: [document_row], next_cursor}. Bank documents are always listed; customer uploads are those created in the time range.

    document_row: doc_id, name, type, owner (customer|bank), session_id, status, status_reason [{code, where, message, ...}], pages, flagged_pages,
    chunks, size, avg_confidence (images only), preview (original|bank|off|expired), preview_kind (image|table|text), created_at, expires_at."""
    q = Query(store, f)
    rows = store.find("obs_documents", {"$or": [{"owner": "bank"}, {"created_at": {"$gte": f.start, "$lte": f.end}}]}, sort=[("created_at", -1)], limit=q.cfg.query_row_cap, projection={"_id": 0})
    rows = [row for row in rows if (not owner or row["owner"] == owner) and (not file_type or row["type"] == file_type) and (not f.session_id or row.get("session_id") == f.session_id)]
    page, cursor = offset_page(rows, f)
    return {"meta": q.meta(), "items": [_document_row(row) for row in page], "next_cursor": cursor}


def document_detail(store, doc_id: str) -> dict | None:
    """{document: document_row, unredacted (a customer's original is shown as uploaded), available (the stored original still exists), pages}.

    pages: [{index, label (page|slide|sheet|section), name, text (masked), flags, preview_id, kind, ocr_summary, ocr}]. ocr is the list of images read on that
    page: {size, method, classification, confidence, flags, blocks [{box (0..1), text, conf}], fields [{field, ocr, vlm, match, resolved_by, box}]}."""
    row = store.one("obs_documents", {"doc_id": doc_id}, projection={"_id": 0})
    if not row:
        return None
    available = previews.original_path(row) is not None
    kind = previews.kind_of(row["type"])
    return {"document": _document_row(row), "unredacted": row["owner"] == "customer" and row.get("preview") == "original", "available": available,
            "pages": [{**page, "kind": kind} for page in row.get("pages", [])]}


def _names(store) -> dict:
    return {row["doc_id"]: row["name"] for row in store.find("obs_documents", {}, projection={"_id": 0, "doc_id": 1, "name": 1})}


def retrievals(store, f: Filters, document: str | None = None, location: str | None = None, cited: bool | None = None) -> dict:
    """{meta, items, next_cursor, cards, total}, one item per retrieved chunk, newest search first.

    item: trace_id, span_id, at, query (null when content is off), doc_id, document, chunk_id, location {kind, page|slide|sheet|rows|start|end|path|section}, label, vector_score,
    keyword_score, rrf_rank, used (given to the model), cited (named in the answer), snippet. Filters: document (name or id), location (text of the label), cited.
    cards: {top_documents [{doc_id, document, retrieved, used, cited}], top_pages [{doc_id, document, label, retrieved, cited}], never_retrieved [{doc_id, name}]}."""
    q = Query(store, f)
    spans = q.spans(["retrieval"], projection={"_id": 0, "input": 0, "output": 0})
    ids = list(dict.fromkeys(span["trace_id"] for span in spans))
    traces = {row["trace_id"]: row for row in store.find("obs_traces", {"trace_id": {"$in": ids}}, projection={"_id": 0, "trace_id": 1, "cited_chunks": 1})}
    names = _names(store)
    every = []
    for span in spans:
        found = attrs(span)
        cited_ids = set(traces.get(span["trace_id"], {}).get("cited_chunks") or [])
        for hit in found.get("hits") or []:
            place = hit.get("location")
            every.append({"trace_id": span["trace_id"], "span_id": span["span_id"], "at": iso(span["started_at"]), "query": found.get("query_original") or found.get("query_used"), "doc_id": hit["doc"],
                          "document": hit.get("document") or names.get(hit["doc"]), "chunk_id": hit["chunk"], "location": place, "label": locations.label(place), "vector_score": hit.get("vector_score"),
                          "keyword_score": hit.get("keyword_score"), "rrf_rank": hit.get("rrf_rank"), "used": bool(hit.get("used")), "cited": hit["chunk"] in cited_ids, "snippet": hit.get("snippet"), "seeded": bool(span.get("seeded"))})
    rows = [row for row in every if (not document or document.lower() in (row["document"] or "").lower() or document == row["doc_id"])
            and (not location or location.lower() in row["label"].lower()) and (cited is None or row["cited"] == cited)]
    docs: dict[str, dict] = {}
    pages: dict[tuple, dict] = {}
    for row in rows:
        doc = docs.setdefault(row["doc_id"], {"doc_id": row["doc_id"], "document": row["document"], "retrieved": 0, "used": 0, "cited": 0})
        page = pages.setdefault((row["doc_id"], row["label"]), {"doc_id": row["doc_id"], "document": row["document"], "label": row["label"], "location": row["location"], "retrieved": 0, "cited": 0})
        for entry in (doc, page):
            entry["retrieved"] += 1
            entry["cited"] += row["cited"]
        doc["used"] += row["used"]
    seen = {row["doc_id"] for row in every}
    bank = store.find("obs_documents", {"owner": "bank"}, projection={"_id": 0, "doc_id": 1, "name": 1})
    page_rows, cursor = offset_page(rows, f)
    return {"meta": q.meta(), "items": page_rows, "next_cursor": cursor, "total": len(rows),
            "cards": {"top_documents": sorted(docs.values(), key=lambda entry: -entry["retrieved"])[:8], "top_pages": sorted(pages.values(), key=lambda entry: -entry["retrieved"])[:8],
                      "never_retrieved": [{"doc_id": row["doc_id"], "name": row["name"]} for row in bank if row["doc_id"] not in seen]}}


def _page_index(row: dict, place: dict | None) -> int:
    pages = row.get("pages") or []
    if place and place.get("kind") == "sheet":
        return next((page["index"] for page in pages if page.get("name") == place.get("sheet")), 0)
    return min(locations.page_index(place), max(0, len(pages) - 1))


def _highlight(row: dict, index: int, place: dict | None, text: str) -> dict:
    """What to mark on the preview of a hit: boxes on a rendered PDF page, lines of a text file, rows of a sheet."""
    found: dict = {}
    place = place or {}
    try:
        if row["type"] == "pdf":
            found["rects"] = previews.highlight_rects(row, index, text)
        if place.get("kind") == "lines":
            found["lines"] = [place["start"], place["end"]]
        elif place.get("kind") == "json":
            source = previews.original_path(row)
            found["lines"] = previews.json_lines(source, place["path"]) if source else None
        if place.get("rows"):
            found["rows"] = place["rows"]
    except Exception:
        pass
    return {key: value for key, value in found.items() if value}


def retrieval_detail(store, trace_id: str) -> dict | None:
    """{trace {trace_id, started_at, session_id, user_message, assistant_message}, searches}.

    searches: one per retrieval span {span_id, at, query, best_score, no_good_match, hits}. hit: chunk_id, doc_id, document, location, label, text (the chunk, masked), vector_score,
    keyword_score, rrf_rank, used, cited, number (the [n] the model saw), sentences (the answer sentences that cite it), preview {preview_id, kind, available, unredacted,
    state, owner, type, name, index} (null when the document has no stored preview) and highlight {rects (0..1 boxes on a PDF page), lines [a, b], rows [a, b]}."""
    trace = store.one("obs_traces", {"trace_id": trace_id}, projection={"_id": 0})
    if not trace:
        return None
    spans = store.find("obs_spans", {"trace_id": trace_id}, sort=[("started_at", 1)], limit=get_settings().observability.span_row_cap, projection={"_id": 0})
    numbers: dict = {}
    for span in spans:
        numbers.update(attrs(span).get("source_numbers") or {})
    cited_ids = set(trace.get("cited_chunks") or [])
    sentences = re.split(r"(?<=[.!?])\s+", trace.get("assistant_message") or "")
    names, documents_ = _names(store), {}
    searches = []
    for span in (span for span in spans if span["type"] == "retrieval"):
        found, hits = attrs(span), []
        for hit in found.get("hits") or []:
            place, doc_id = hit.get("location"), hit["doc"]
            if doc_id not in documents_:
                documents_[doc_id] = store.one("obs_documents", {"doc_id": doc_id}, projection={"_id": 0})
            row, number = documents_[doc_id], numbers.get(hit["chunk"])
            chunk = store.one("chunks", {"chunk_id": hit["chunk"]}, projection={"_id": 0, "text": 1})
            text = mask_text(chunk["text"]) if chunk else hit.get("snippet") or ""
            preview = highlight = None
            if row:
                index = _page_index(row, place)
                available = previews.original_path(row) is not None
                preview = {"preview_id": f"{doc_id}-p{index}", "kind": previews.kind_of(row["type"]), "available": available, "state": row.get("preview"), "owner": row["owner"], "type": row["type"], "name": row["name"], "index": index,
                           "unredacted": row["owner"] == "customer" and row.get("preview") == "original"}
                highlight = _highlight(row, index, place, text) if available else {}
            hits.append({"chunk_id": hit["chunk"], "doc_id": doc_id, "document": hit.get("document") or names.get(doc_id), "location": place, "label": locations.label(place), "text": text,
                         "vector_score": hit.get("vector_score"), "keyword_score": hit.get("keyword_score"), "rrf_rank": hit.get("rrf_rank"), "used": bool(hit.get("used")), "cited": hit["chunk"] in cited_ids,
                         "number": number, "sentences": [item for item in sentences if number and f"[{number}]" in item], "preview": preview, "highlight": highlight})
        searches.append({"span_id": span["span_id"], "at": iso(span["started_at"]), "query": found.get("query_original") or found.get("query_used"), "best_score": found.get("best_score"),
                         "no_good_match": bool(found.get("no_good_match")), "hits": hits})
    return {"trace": {"trace_id": trace_id, "started_at": iso(at(trace["started_at"])), "session_id": trace.get("session_id"), "user_message": trace.get("user_message"), "assistant_message": trace.get("assistant_message")}, "searches": searches}
