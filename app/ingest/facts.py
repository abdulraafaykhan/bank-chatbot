"""A short "facts" document generated once from config/flows/*.yaml and ingested like any bank document."""

import json

from app.config import ROOT, get_settings
from app.ingest.models import DocumentMeta, digest, utcnow
from app.log import log


def _join(values: list[str]) -> str:
    text = get_settings().knowledge["facts"]["join_last"]
    return values[0] if len(values) == 1 else ", ".join(values[:-1]) + text + values[-1]


def slot_line(step: dict) -> str:
    """The "- slot: ..." line for one flow step; shared with the router so a question gets the same words the facts document holds."""
    facts = get_settings().knowledge["facts"]
    if step["type"] == "choice":
        line = facts["choice"].format(slot=step["slot"].replace("_", " "), options=_join([option["label"] for option in step["options"]]))
        if aliases := facts["slot_aliases"].get(step["slot"]):
            line += facts["aliases"].format(aliases=_join(aliases))
        numbers = [option["value"] for option in step["options"] if isinstance(option["value"], int)]
        if numbers:
            line += facts["range"].format(min=min(numbers), max=max(numbers))
        return line
    fields = step["new_address_fields"]
    return facts["address"].format(min=fields["line1"]["min"], max=fields["line1"]["max"], digits=fields["pin"]["digits"])


def build_facts() -> str:
    """Markdown from the flow definitions: the options a customer may choose and the address rules. Wording comes from config."""
    cfg = get_settings()
    facts = cfg.knowledge["facts"]
    lines = [f"# {facts['title']}"]
    for flow in cfg.flows.values():
        lines += ["", f"## {flow['title']}"]
        lines += [slot_line(step) for step in flow["steps"] if step["slot"] not in facts["skip_slots"]]
    return "\n".join(lines) + "\n"


def ingest_facts(pipeline, *, defer_embeddings=False) -> dict:
    """Skip when the source YAML is unchanged; otherwise replace the old version (its chunks, sections and document row)."""
    cfg = get_settings()
    # Hash the inputs, not the output, so a change that does not alter the text still refreshes the record.
    source_hash = digest(json.dumps({"flows": cfg.flows, "facts": cfg.knowledge["facts"]}, sort_keys=True, default=str))
    store = pipeline.store
    current = store.one("documents", {"namespace": "bank", "doc_type": "facts"})
    if current and current.get("source_hash") == source_hash and current["processing_state"] in {"ready", "partial"}:
        log.step("INGEST", "facts document unchanged; skipped", doc=current["doc_id"], source_hash=source_hash[:8])
        return {**current, "skipped": True}
    if current:
        for name in ("chunks", "sections"):
            store.delete(name, {"doc_id": current["doc_id"]})
        store.delete("documents", {"doc_id": current["doc_id"]})
        log.step("INGEST", "facts document replaced", old=current["doc_id"], source_hash=source_hash[:8])
    path = ROOT / cfg.knowledge["facts"]["file"]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(build_facts(), encoding="utf-8")
    meta = DocumentMeta(title=cfg.knowledge["facts"]["title"], doc_type="facts", version=source_hash[:8], effective_date=utcnow().date().isoformat())
    result = pipeline.ingest(path, meta, defer_embeddings=defer_embeddings)
    store.patch("documents", {"doc_id": result["doc_id"]}, {"$set": {"source_hash": source_hash}})
    return {**result, "source_hash": source_hash}
