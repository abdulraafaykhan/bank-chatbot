# D10e. Data: image extractions and rate tables

A grey box is a collection (file:line is its index definition in app/db.py, or its first use). A green box is a function that reads (r), writes (w) or both. The diagram shows up to 3 functions per collection; the complete list is in the Table tab.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart LR
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  subgraph g0["Collections"]
    direction LR
    col_extractions[("extractions<br/>app/db.py:94")]
    col_rate_rows[("rate_rows<br/>app/db.py:92")]
    col_rate_tables[("rate_tables<br/>app/db.py:93")]
  end
  subgraph g1["Functions"]
    direction LR
    fn_app_ingest_images_py__ImageCascade_extract["ImageCascade.extract<br/>app/ingest/images.py:266"]
    fn_app_uploads_py__UploadService_retry["UploadService.retry<br/>app/uploads.py:174"]
    fn_app_ingest_pipeline_py__Pipeline_ingest["Pipeline.ingest<br/>app/ingest/pipeline.py:102"]
    fn_app_rag_py___not_listed["_not_listed<br/>app/rag.py:405"]
    fn_app_rag_py__lookup_rate["lookup_rate<br/>app/rag.py:425"]
    fn_scripts_retry_gate1_images_py__main["main<br/>scripts/retry_gate1_images.py:23"]
  end
  fn_app_ingest_images_py__ImageCascade_extract -.->|"rw"| col_extractions
  fn_app_uploads_py__UploadService_retry -.->|"rw"| col_extractions
  fn_app_ingest_pipeline_py__Pipeline_ingest -.->|"r"| col_extractions
  fn_app_rag_py___not_listed -.->|"r"| col_rate_rows
  fn_app_rag_py__lookup_rate -.->|"r"| col_rate_rows
  fn_scripts_retry_gate1_images_py__main -.->|"w"| col_rate_rows
  class fn_app_ingest_images_py__ImageCascade_extract,fn_app_uploads_py__UploadService_retry,fn_app_ingest_pipeline_py__Pipeline_ingest,fn_app_rag_py___not_listed,fn_app_rag_py__lookup_rate,fn_scripts_retry_gate1_images_py__main code
  class col_extractions,col_rate_rows,col_rate_tables data
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| extractions | `app/db.py:94` |  | MongoDB collection |
| rate_rows | `app/db.py:92` |  | MongoDB collection |
| rate_tables | `app/db.py:93` |  | MongoDB collection |
| ImageCascade.extract | `app/ingest/images.py:266` |  | `embedded` is a picture inside a document whose text is already extracted: only table or form content is worth the model. |
| UploadService.retry | `app/uploads.py:174` |  | Retry only what failed: the cached results of the crops the image reader could not read are dropped, the parse checkpoint and the good crops are kept, and the worker picks the file up again. |
| Pipeline.ingest | `app/ingest/pipeline.py:102` |  |  |
| _not_listed | `app/rag.py:405` |  | No row matches: say which tenures (or segments) the table lists for this product instead of answering from another row. |
| lookup_rate | `app/rag.py:425` |  |  |
| main | `scripts/retry_gate1_images.py:23` |  |  |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| ImageCascade.extract | extractions | data | `app/ingest/images.py:524` | found (write) |
| UploadService.retry | extractions | data | `app/uploads.py:182` | found (write) |
| Pipeline.ingest | extractions | data | `app/ingest/pipeline.py:253` | found (read) |
| _not_listed | rate_rows | data | `app/rag.py:409` | found (read) |
| lookup_rate | rate_rows | data | `app/rag.py:464` | found (read) |
| main | rate_rows | data | `scripts/retry_gate1_images.py:65` | found (write) |

## All readers and writers

| Collection | Mode | Function | File:line |
|---|---|---|---|
| extractions | r | `ImageCascade.extract` | `app/ingest/images.py:276` |
| extractions | r | `Pipeline.ingest` | `app/ingest/pipeline.py:253` |
| extractions | r | `record_document` | `app/previews.py:219` |
| extractions | r | `UploadService.retry` | `app/uploads.py:180` |
| extractions | r | `Cascade.extract` | `eval/ocr_eval.py:174` |
| extractions | r | `relocate` | `scripts/ingest_bank_docs.py:87` |
| extractions | r | `run` | `scripts/inspect_db.py:79` |
| extractions | w | `ImageCascade.extract` | `app/ingest/images.py:524` |
| extractions | w | `ImageCascade.extract` | `app/ingest/images.py:292` |
| extractions | w | `UploadService.retry` | `app/uploads.py:182` |
| extractions | w | `main` | `scripts/retry_gate1_images.py:40` |
| rate_rows | r | `_not_listed` | `app/rag.py:409` |
| rate_rows | r | `lookup_rate` | `app/rag.py:464` |
| rate_rows | w | `main` | `scripts/retry_gate1_images.py:65` |
