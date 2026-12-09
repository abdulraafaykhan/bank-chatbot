# D5. Upload pipeline: from the attach button to a Ready file

A customer file is validated and stored at upload, then a background worker parses it, reads images (local OCR first, the vision model only when the cascade decides), compares the readings field by field, chunks, embeds and stores it. The question path is in 05b-upload-question.md. Part 2 of 8: Validate and store. A dashed box leads to another part; the Table tab lists each hand-off.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart TB
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  subgraph g0["Validate and store"]
    direction TB
    save["UploadService.save<br/>app/uploads.py:29"]
    validate["validate_file<br/>app/ingest/validation.py:17"]
    documents[("documents<br/>app/db.py:77")]
    keep["keep_original<br/>app/previews.py:79"]
  end
  from_p1(["comes from part 1: Browser<br/>and API<br/>app/api.py:61"])
  to_p3(["continues in part 3:<br/>Background worker<br/>app/uploads.py:371"])
  from_p1 -->|"run_in_threadpool(save)"| save
  save -->|"validate_file"| validate
  save -.->|"put"| documents
  save -->|"keep_original"| keep
  documents -->|"queued row is picked up"| to_p3
  class save,validate,keep code
  class documents data
  class from_p1,to_p3 stub
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| UploadService.save | `app/uploads.py:29` | `config/settings.yaml:81` uploads.allowed_extensions<br>`config/settings.yaml:71` uploads.max_files_per_session | Type, size, session allowance; writes the file and a documents row (Uploading). |
| validate_file | `app/ingest/validation.py:17` | `config/knowledge.yaml:9` parsing.zip_ratio_limit<br>`config/knowledge.yaml:8` parsing.executable_extensions | Magic bytes, executables, zip bombs, password protection. |
| documents | `app/db.py:77` |  | MongoDB collection |
| keep_original | `app/previews.py:79` |  | Copy kept for dashboard previews, apart from the session files. |
| comes from part 1: Browser and API | `app/api.py:61` |  | These arrows come from part 1. |
| continues in part 3: Background worker | `app/uploads.py:371` |  | These arrows continue in part 3. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| comes from part 1: Browser and API | UploadService.save | flow |  | not a call (order or data flow) |
| UploadService.save | validate_file | call | `app/uploads.py:54` | found (exact) |
| UploadService.save | documents | data | `app/uploads.py:93` | found (write) |
| UploadService.save | keep_original | call | `app/uploads.py:95` | found (exact) |
| documents | continues in part 3: Background worker | flow |  | not a call (order or data flow) |

## Hand-offs between parts

| From | Arrow | To | Where |
|---|---|---|---|
| POST /api/upload (part 1) | run_in_threadpool(save) | UploadService.save | this part |
| collection:documents | queued row is picked up | UploadWorker._run | part 3 |
