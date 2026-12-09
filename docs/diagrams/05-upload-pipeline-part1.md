# D5. Upload pipeline: from the attach button to a Ready file

A customer file is validated and stored at upload, then a background worker parses it, reads images (local OCR first, the vision model only when the cascade decides), compares the readings field by field, chunks, embeds and stores it. The question path is in 05b-upload-question.md. Part 1 of 8: Browser and API. A dashed box leads to another part; the Table tab lists each hand-off.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart TB
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  subgraph g0["Browser and API"]
    direction TB
    attach["attach<br/>frontend/src/chat/useChat.js:92"]
    route["POST /api/upload<br/>app/api.py:61"]
    limit("uploads.max_mb = 10<br/>config/settings.yaml:70")
  end
  to_p2(["continues in part 2:<br/>Validate and store<br/>app/uploads.py:29"])
  attach ==>|"multipart upload"| route
  route -.->|"size cap"| limit
  route -->|"run_in_threadpool(save)"| to_p2
  class attach,route code
  class limit config
  class to_p2 stub
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| attach | `frontend/src/chat/useChat.js:92` |  | Checks type, size and count in the browser, then POSTs the file. |
| POST /api/upload | `app/api.py:61` |  | Reads at most uploads.max_mb plus a small margin. |
| uploads.max_mb | `config/settings.yaml:70` | `uploads.max_mb` | value `10` |
| continues in part 2: Validate and store | `app/uploads.py:29` |  | These arrows continue in part 2. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| attach | POST /api/upload | http | `frontend/src/chat/useChat.js:104` | found (api) |
| POST /api/upload | uploads.max_mb | cfg |  | declared |
| POST /api/upload | continues in part 2: Validate and store | flow |  | not a call (order or data flow) |

## Hand-offs between parts

| From | Arrow | To | Where |
|---|---|---|---|
| POST /api/upload | run_in_threadpool(save) | UploadService.save | part 2 |
