# D5. Upload pipeline: from the attach button to a Ready file

A customer file is validated and stored at upload, then a background worker parses it, reads images (local OCR first, the vision model only when the cascade decides), compares the readings field by field, chunks, embeds and stores it. The question path is in 05b-upload-question.md. Part 4 of 8: Image cascade. A dashed box leads to another part; the Table tab lists each hand-off.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart TB
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  subgraph g0["Image cascade"]
    direction TB
    cascade["ImageCascade.extract<br/>app/ingest/images.py:266"]
    extractions[("extractions<br/>app/db.py:94")]
    ocr["run_ocr<br/>app/ingest/images.py:31"]
    classify["classify<br/>app/ingest/images.py:73"]
    budget["Pipeline.ingest.budget<br/>app/ingest/pipeline.py:186"]
  end
  from_p3(["comes from part 3:<br/>Background worker<br/>app/ingest/pipeline.py:102"])
  to_p5(["continues in part 5: Image<br/>cascade<br/>app/llm.py:312"])
  to_p6(["continues in part 6: Image<br/>cascade<br/>app/ingest/images.py:189"])
  from_p3 -->|"each image element"| cascade
  cascade -.->|"cache by image hash"| extractions
  cascade -->|"run_ocr (self.ocr)"| ocr
  cascade -->|"classify"| classify
  cascade -->|"budget()"| budget
  cascade -->|"only when the cascade<br/>says so"| to_p5
  cascade -->|"compare_fields"| to_p5
  cascade -->|"resolve (re-read)"| to_p5
  cascade -->|"field_flags"| to_p6
  class cascade,ocr,classify,budget code
  class extractions data
  class from_p3,to_p5,to_p6 stub
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| ImageCascade.extract | `app/ingest/images.py:266` | `config/knowledge.yaml:22` images.cache_version<br>`config/knowledge.yaml:17` images.decorative_min_area | Cache, decorative filter, OCR, then the cascade decision. |
| extractions | `app/db.py:94` |  | MongoDB collection |
| run_ocr | `app/ingest/images.py:31` | `config/settings.yaml:101` ocr.engine | Local OCR (free). |
| classify | `app/ingest/images.py:73` | `config/settings.yaml:102` ocr.min_confidence<br>`config/knowledge.yaml:23` images.paragraph_min_words | Paragraph, table or form; the model is asked only when this says so. |
| Pipeline.ingest.budget | `app/ingest/pipeline.py:186` | `config/settings.yaml:77` uploads.vlm_pages_per_file<br>`config/settings.yaml:78` uploads.vlm_pages_per_session | Vision pages one file and one session may spend. |
| comes from part 3: Background worker | `app/ingest/pipeline.py:102` |  | These arrows come from part 3. |
| continues in part 5: Image cascade | `app/llm.py:312` |  | These arrows continue in part 5. |
| continues in part 6: Image cascade | `app/ingest/images.py:189` |  | These arrows continue in part 6. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| comes from part 3: Background worker | ImageCascade.extract | call | `app/ingest/pipeline.py:208` | found (inferred) |
| ImageCascade.extract | extractions | data | `app/ingest/images.py:524` | found (write) |
| ImageCascade.extract | run_ocr | flow |  | not a call (order or data flow) |
| ImageCascade.extract | classify | call | `app/ingest/images.py:311` | found (exact) |
| ImageCascade.extract | Pipeline.ingest.budget | flow |  | not a call (order or data flow) |
| ImageCascade.extract | continues in part 5: Image cascade | flow |  | not a call (order or data flow) |
| ImageCascade.extract | continues in part 5: Image cascade | call | `app/ingest/images.py:430` | found (inferred) |
| ImageCascade.extract | continues in part 5: Image cascade | call | `app/ingest/images.py:430` | found (inferred) |
| ImageCascade.extract | continues in part 6: Image cascade | call | `app/ingest/images.py:463` | found (exact) |

## Hand-offs between parts

| From | Arrow | To | Where |
|---|---|---|---|
| Pipeline.ingest (part 3) | each image element | ImageCascade.extract | this part |
| ImageCascade.extract | only when the cascade says so | LLMClient.vision | part 5 |
| ImageCascade.extract | compare_fields | compare_fields | part 5 |
| ImageCascade.extract | resolve (re-read) | resolve | part 5 |
| ImageCascade.extract | field_flags | field_flags | part 6 |
