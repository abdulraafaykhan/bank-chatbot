# D5. Upload pipeline: from the attach button to a Ready file

A customer file is validated and stored at upload, then a background worker parses it, reads images (local OCR first, the vision model only when the cascade decides), compares the readings field by field, chunks, embeds and stores it. The question path is in 05b-upload-question.md. Part 8 of 8: Status and retry. A dashed box leads to another part; the Table tab lists each hand-off.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart TB
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  subgraph g0["Status and retry"]
    direction TB
    status["UploadService._status<br/>app/uploads.py:158"]
    poll["GET<br/>/api/upload/{attachment_id}<br/>app/api.py:62"]
    retry["UploadService.retry<br/>app/uploads.py:174"]
  end
  from_p3(["comes from part 3:<br/>Background worker<br/>app/uploads.py:106"])
  to_p3(["continues in part 3:<br/>Background worker<br/>app/uploads.py:106"])
  from_p3 -->|"_status"| status
  poll -->|"reads the card"| status
  retry -->|"process again"| to_p3
  class status,poll,retry code
  class from_p3,to_p3 stub
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| UploadService._status | `app/uploads.py:158` | `config/reasons.yaml:57` upload_reasons | Status and plain reasons shown on the file card. |
| GET /api/upload/{attachment_id} | `app/api.py:62` |  | The browser polls until Ready or Partial. |
| UploadService.retry | `app/uploads.py:174` |  | Retry only the failed image reads whose reason says trying again can help. |
| comes from part 3: Background worker | `app/uploads.py:106` |  | These arrows come from part 3. |
| continues in part 3: Background worker | `app/uploads.py:106` |  | These arrows continue in part 3. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| comes from part 3: Background worker | UploadService._status | call | `app/uploads.py:146` | found (exact) |
| GET /api/upload/{attachment_id} | UploadService._status | flow |  | not a call (order or data flow) |
| UploadService.retry | continues in part 3: Background worker | flow |  | not a call (order or data flow) |

## Hand-offs between parts

| From | Arrow | To | Where |
|---|---|---|---|
| UploadService.process (part 3) | _status | UploadService._status | this part |
| UploadService.retry | process again | UploadService.process | part 3 |
