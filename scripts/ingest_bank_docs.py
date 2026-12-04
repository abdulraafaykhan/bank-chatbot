"""Ingest once by hash; resume incomplete jobs and pending embeddings."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rich.progress import track

from app import obs
from app.config import ROOT
from app.db import close_db
from app.ingest.facts import ingest_facts
from app.ingest.models import DocumentMeta
from app.ingest.pipeline import Pipeline
from app.log import log


def sync_tags(store, doc_id, entry):
    """Apply product/doc_type edits from the manifest to an already ingested document and its chunks and sections."""
    tags = {key: entry[key] for key in ("product", "doc_type")}
    for name, query in (("documents", {"doc_id": doc_id}), ("chunks", {"doc_id": doc_id}), ("sections", {"doc_id": doc_id})):
        for row in store.find(name, query):
            if any(row.get(key) != value for key, value in tags.items()):
                store.patch(name, {key: row[key] for key in (("doc_id",) if name == "documents" else ("chunk_id",) if name == "chunks" else ("section_id",))}, {"$set": tags})


def ingest_bank_docs(*, defer_embeddings=False):
    folder = ROOT / "data/bank_docs"
    entries = json.loads((folder / "manifest.json").read_text())
    pipeline = Pipeline()
    results, paused = [], False
    for entry in track(entries, description="Bank document ingestion"):
        path = folder / entry["filename"]
        result = pipeline.ingest(
            path, DocumentMeta.model_validate(entry), defer_embeddings=defer_embeddings
        )
        sync_tags(pipeline.store, result["doc_id"], entry)
        results.append(
            {
                "filename": path.name,
                "doc_id": result["doc_id"],
                "state": result["processing_state"],
                "skipped": result.get("skipped", False),
            }
        )
        log.step("INGEST", "document progress", **results[-1])
        if result.get("paused_quota"):
            paused = True
            break
    if not paused:
        # Generated once here from config/flows/*.yaml, never per chat session.
        facts = ingest_facts(pipeline, defer_embeddings=defer_embeddings)
        results.append({"filename": "facts (generated)", "doc_id": facts["doc_id"], "state": facts["processing_state"], "skipped": facts.get("skipped", False)})
        log.step("INGEST", "document progress", **results[-1])
    (ROOT / "data/bank_docs/ingest_report.json").write_text(
        json.dumps(results, indent=2)
    )
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--defer-embeddings", action="store_true")
    options = parser.parse_args()
    try:
        # One script trace per run (docs/08 section 1); the queue is drained before the Mongo client closes.
        with log.request("script:ingest_bank_docs"):
            ingest_bank_docs(defer_embeddings=options.defer_embeddings)
    finally:
        obs.writer.flush()
        close_db()
