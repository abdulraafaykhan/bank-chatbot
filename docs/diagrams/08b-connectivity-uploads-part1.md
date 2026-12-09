# D8b. Connectivity: uploads, parsing, OCR and ingest

One box per module with its purpose (the first line of its docstring). An arrow is an import inside this part; its label is the number of function-to-function call edges found between the two modules (exact or inferred; name-only guesses are left out). Imports to and from modules outside this part are listed in the Table tab. Part 1 of 3: Uploads and views.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart LR
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  m_app_uploads_py["uploads.py<br/>app/uploads.py:1"]
  m_app_upload_view_py["upload_view.py<br/>app/upload_view.py:1"]
  m_app_previews_py["previews.py<br/>app/previews.py:1"]
  m_app_locations_py["locations.py<br/>app/locations.py:1"]
  m_app_vision_py["vision.py<br/>app/vision.py:1"]
  m_app_uploads_py -->|"4 calls"| m_app_previews_py
  class m_app_uploads_py,m_app_upload_view_py,m_app_previews_py,m_app_locations_py,m_app_vision_py code
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| uploads.py | `app/uploads.py:1` |  | Owning-session file access, one ingestion worker and TTL cleanup. |
| upload_view.py | `app/upload_view.py:1` |  | Find a customer's own upload and show its stored extraction in code; no model is involved. |
| previews.py | `app/previews.py:1` |  | File previews for the dashboard: the file the system worked on, how well it was read, and where a chunk came from. |
| locations.py | `app/locations.py:1` |  | Where in a file a chunk came from: page, slide, sheet and rows, lines, JSON path, section or image. |
| vision.py | `app/vision.py:1` |  | Conservative JSON and OCR checks for a single vision crop. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| uploads.py | previews.py | import | `app/uploads.py:12` | found (import) |

## Imports outside this part

| Module | Imports (calls found) | Imported by (calls found) |
|---|---|---|
| `app/uploads.py` | `app/config.py` (8), `app/ingest/models.py` (12), `app/ingest/pipeline.py` (2), `app/ingest/store.py` (20), `app/ingest/validation.py` (2), `app/llm.py`, `app/log.py` (12), `app/reasons.py` (1), `app/usage.py` (1) | `app/uploads.py` (3), `app/uploads.py` (4), `app/uploads.py` (1), `app/uploads.py` (2), `app/uploads.py` (3) |
| `app/upload_view.py` | `app/config.py` (14), `app/ingest/models.py` (1), `app/names.py` (6), `app/obs.py` (2), `app/rag.py` (1) | `app/upload_view.py` (2), `app/upload_view.py` (16) |
| `app/previews.py` | `app/config.py` (3), `app/ingest/models.py` (3), `app/ingest/parsers.py` (3), `app/log.py` (1), `app/obs.py` | `app/previews.py` (1), `app/previews.py` (1), `app/previews.py` (8), `app/previews.py` (1), `app/previews.py` (7) |
| `app/locations.py` | none | `app/locations.py` (1), `app/locations.py` (3), `app/locations.py` (1) |
| `app/vision.py` | `app/log.py` (3) | `app/vision.py` (2), `app/vision.py` (4), `app/vision.py` (4), `app/vision.py` (2) |
