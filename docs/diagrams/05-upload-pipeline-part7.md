# D5. Upload pipeline: from the attach button to a Ready file

A customer file is validated and stored at upload, then a background worker parses it, reads images (local OCR first, the vision model only when the cascade decides), compares the readings field by field, chunks, embeds and stores it. The question path is in 05b-upload-question.md. Part 7 of 8: Chunk, embed, store. A dashed box leads to another part; the Table tab lists each hand-off.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart TB
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  subgraph g0["Chunk, embed, store"]
    direction TB
    chunk["chunk_elements<br/>app/ingest/chunking.py:45"]
    store[("chunks<br/>app/db.py:83")]
    embed["Pipeline.embed_document<br/>app/ingest/pipeline.py:340"]
    embeddings{{"Embeddings.embed<br/>app/ingest/embeddings.py:25"}}
  end
  from_p3(["comes from part 3:<br/>Background worker<br/>app/ingest/pipeline.py:102"])
  from_p3 -->|"chunk_elements"| chunk
  from_p3 -.->|"put sections and chunks"| store
  from_p3 -->|"embed_document (unless<br/>deferred)"| embed
  embed -->|"embed"| embeddings
  class chunk,embed code
  class embeddings model
  class store data
  class from_p3 stub
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| chunk_elements | `app/ingest/chunking.py:45` | `config/settings.yaml:92` chunking.prose_tokens<br>`config/settings.yaml:74` uploads.chunks_per_file | Sections and chunks with their location. |
| chunks | `app/db.py:83` |  | MongoDB collection |
| Pipeline.embed_document | `app/ingest/pipeline.py:340` |  | Embeds new chunks, resumable after a quota pause. |
| Embeddings.embed | `app/ingest/embeddings.py:25` | `config/settings.yaml:27` models.embed<br>`config/settings.yaml:85` quotas.embed_requests_per_day | Embedding model in batches. |
| comes from part 3: Background worker | `app/ingest/pipeline.py:102` |  | These arrows come from part 3. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| comes from part 3: Background worker | chunk_elements | call | `app/ingest/pipeline.py:250` | found (exact) |
| comes from part 3: Background worker | chunks | data | `app/ingest/pipeline.py:288` | found (write) |
| comes from part 3: Background worker | Pipeline.embed_document | call | `app/ingest/pipeline.py:324` | found (exact) |
| Pipeline.embed_document | Embeddings.embed | call | `app/ingest/pipeline.py:356` | found (inferred) |

## Hand-offs between parts

| From | Arrow | To | Where |
|---|---|---|---|
| Pipeline.ingest (part 3) | chunk_elements | chunk_elements | this part |
| Pipeline.ingest (part 3) | put sections and chunks | collection:chunks | this part |
| Pipeline.ingest (part 3) | embed_document (unless deferred) | Pipeline.embed_document | this part |
