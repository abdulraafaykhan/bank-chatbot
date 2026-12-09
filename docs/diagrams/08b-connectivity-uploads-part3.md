# D8b. Connectivity: uploads, parsing, OCR and ingest

One box per module with its purpose (the first line of its docstring). An arrow is an import inside this part; its label is the number of function-to-function call edges found between the two modules (exact or inferred; name-only guesses are left out). Imports to and from modules outside this part are listed in the Table tab. Part 3 of 3: Image cascade.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart LR
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  m_app_ingest_images_py["images.py<br/>app/ingest/images.py:1"]
  m_app_ingest_fields_py["fields.py<br/>app/ingest/fields.py:1"]
  m_app_ingest_images_py -->|"11 calls"| m_app_ingest_fields_py
  class m_app_ingest_images_py,m_app_ingest_fields_py code
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| images.py | `app/ingest/images.py:1` |  | Cached OCR triage and conservative crop-level dual extraction. |
| fields.py | `app/ingest/fields.py:1` |  | Per-field OCR/VLM comparison for forms and screenshots. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| images.py | fields.py | import | `app/ingest/images.py:14` | found (import) |

## Imports outside this part

| Module | Imports (calls found) | Imported by (calls found) |
|---|---|---|
| `app/ingest/images.py` | `app/config.py` (6), `app/ingest/models.py` (3), `app/llm.py` (10), `app/log.py` (9), `app/vision.py` (4) | `app/ingest/images.py` (2), `app/ingest/images.py` (3), `app/ingest/images.py` (1), `app/ingest/images.py` (2) |
| `app/ingest/fields.py` | `app/config.py` (1), `app/log.py` (9), `app/money.py` (1), `app/vision.py` (2) | `app/ingest/fields.py` (2) |
