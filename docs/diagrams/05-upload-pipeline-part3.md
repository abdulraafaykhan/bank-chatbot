# D5. Upload pipeline: from the attach button to a Ready file

A customer file is validated and stored at upload, then a background worker parses it, reads images (local OCR first, the vision model only when the cascade decides), compares the readings field by field, chunks, embeds and stores it. The question path is in 05b-upload-question.md. Part 3 of 8: Background worker. A dashed box leads to another part; the Table tab lists each hand-off.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart TB
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  subgraph g0["Background worker"]
    direction TB
    worker["UploadWorker._run<br/>app/uploads.py:371"]
    process["UploadService.process<br/>app/uploads.py:106"]
    ingest["Pipeline.ingest<br/>app/ingest/pipeline.py:102"]
    parse["parse_file<br/>app/ingest/parsers.py:309"]
    logo["drop_repeated<br/>app/ingest/parsers.py:46"]
  end
  from_p2(["comes from part 2: Validate<br/>and store<br/>app/db.py:77"])
  to_p4(["continues in part 4: Image<br/>cascade<br/>app/ingest/images.py:266"])
  to_p7(["continues in part 7: Chunk,<br/>embed, store<br/>app/ingest/chunking.py:45"])
  to_p8(["continues in part 8: Status<br/>and retry<br/>app/uploads.py:158"])
  from_p8(["comes from part 8: Status<br/>and retry<br/>app/uploads.py:174"])
  from_p2 -->|"queued row is picked up"| worker
  worker -->|"process"| process
  process -->|"ingest"| ingest
  ingest -->|"parse_file"| parse
  parse -->|"drop_repeated"| logo
  ingest -->|"each image element"| to_p4
  ingest -->|"chunk_elements"| to_p7
  ingest -.->|"put sections and chunks"| to_p7
  ingest -->|"embed_document (unless<br/>deferred)"| to_p7
  process -->|"_status"| to_p8
  from_p8 -->|"process again"| process
  class worker,process,ingest,parse,logo code
  class from_p2,to_p4,to_p7,to_p8,from_p8 stub
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| UploadWorker._run | `app/uploads.py:371` | `config/knowledge.yaml:93` worker.poll_seconds | Polls for queued documents and runs process(). |
| UploadService.process | `app/uploads.py:106` |  | Sets Processing, runs the pipeline, then Ready, Partial or Failed with reasons. |
| Pipeline.ingest | `app/ingest/pipeline.py:102` |  | Stages: parse, image, chunk, store, embed; resumable from a checkpoint. |
| parse_file | `app/ingest/parsers.py:309` | `config/settings.yaml:73` uploads.digital_pages_per_file<br>`config/settings.yaml:76` uploads.scanned_pages_per_file | Text, tables and images per file type. |
| drop_repeated | `app/ingest/parsers.py:46` | `config/knowledge.yaml:5` parsing.embedded_image_repeat_pages<br>`config/knowledge.yaml:4` parsing.embedded_image_min_pixels | Logo filter: small or repeated pictures inside a document are dropped. |
| comes from part 2: Validate and store | `app/db.py:77` |  | These arrows come from part 2. |
| continues in part 4: Image cascade | `app/ingest/images.py:266` |  | These arrows continue in part 4. |
| continues in part 7: Chunk, embed, store | `app/ingest/chunking.py:45` |  | These arrows continue in part 7. |
| continues in part 8: Status and retry | `app/uploads.py:158` |  | These arrows continue in part 8. |
| comes from part 8: Status and retry | `app/uploads.py:174` |  | These arrows come from part 8. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| comes from part 2: Validate and store | UploadWorker._run | flow |  | not a call (order or data flow) |
| UploadWorker._run | UploadService.process | call | `app/uploads.py:397` | found (inferred) |
| UploadService.process | Pipeline.ingest | call | `app/uploads.py:111` | found (inferred) |
| Pipeline.ingest | parse_file | call | `app/ingest/pipeline.py:169` | found (exact) |
| parse_file | drop_repeated | flow |  | not a call (order or data flow) |
| Pipeline.ingest | continues in part 4: Image cascade | call | `app/ingest/pipeline.py:208` | found (inferred) |
| Pipeline.ingest | continues in part 7: Chunk, embed, store | call | `app/ingest/pipeline.py:250` | found (exact) |
| Pipeline.ingest | continues in part 7: Chunk, embed, store | data |  | declared |
| Pipeline.ingest | continues in part 7: Chunk, embed, store | call | `app/ingest/pipeline.py:250` | found (exact) |
| UploadService.process | continues in part 8: Status and retry | call | `app/uploads.py:146` | found (exact) |
| comes from part 8: Status and retry | UploadService.process | flow |  | not a call (order or data flow) |

## Hand-offs between parts

| From | Arrow | To | Where |
|---|---|---|---|
| collection:documents (part 2) | queued row is picked up | UploadWorker._run | this part |
| Pipeline.ingest | each image element | ImageCascade.extract | part 4 |
| Pipeline.ingest | chunk_elements | chunk_elements | part 7 |
| Pipeline.ingest | put sections and chunks | collection:chunks | part 7 |
| Pipeline.ingest | embed_document (unless deferred) | Pipeline.embed_document | part 7 |
| UploadService.process | _status | UploadService._status | part 8 |
| UploadService.retry (part 8) | process again | UploadService.process | this part |
