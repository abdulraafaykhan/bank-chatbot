# D12b. Frontend: observability pages and the /api/obs routes they call

A green box is a component, hook or helper with its file and line. A thick arrow is a fetch to a route found in the code (helper name on the arrow); a thin arrow is an import. Every page reads /api/obs/* with the admin token, which the page keeps in memory only. Part 2 of 6: pages 5 to 8.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart LR
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  subgraph g0["Pages, components and hooks"]
    direction LR
    n0["ToolsPage<br/>frontend/src/obs/ToolsPage.jsx:15"]
    n1["RagPage<br/>frontend/src/obs/RagPage.jsx:53"]
    n2["IngestionPage<br/>frontend/src/obs/IngestionPage.jsx:35"]
    n3["OcrPage<br/>frontend/src/obs/OcrPage.jsx:56"]
  end
  subgraph g1["API routes"]
    direction LR
    n4["GET /api/obs/ingestion<br/>app/obs_api.py:80"]
    n5["GET /api/obs/ocr<br/>app/obs_api.py:80"]
    n6["GET /api/obs/rag<br/>app/obs_api.py:80"]
    n7["GET /api/obs/tools<br/>app/obs_api.py:80"]
  end
  n2 ==>|"useObsQuery"| n4
  n3 ==>|"useObsQuery"| n5
  n1 ==>|"useObsQuery"| n6
  n0 ==>|"useObsQuery"| n7
  class n0,n1,n2,n3,n4,n5,n6,n7 code
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| ToolsPage | `frontend/src/obs/ToolsPage.jsx:15` |  | tools that were offered but never called; how often each limit was hit; how often each tool was visible to the model. |
| RagPage | `frontend/src/obs/RagPage.jsx:53` |  | good match, citation stats and rate lookups. A search row opens its passages with scores. |
| IngestionPage | `frontend/src/obs/IngestionPage.jsx:35` |  | Delete events are not captured, so only accepted and rejected uploads are counted. |
| OcrPage | `frontend/src/obs/OcrPage.jsx:56` |  | OCR and VLM: engine latency and size of what was read, empty-extraction rate, VLM share, and OCR-against-VLM comparisons. |
| GET /api/obs/ingestion | `app/obs_api.py:80` |  |  |
| GET /api/obs/ocr | `app/obs_api.py:80` |  |  |
| GET /api/obs/rag | `app/obs_api.py:80` |  |  |
| GET /api/obs/tools | `app/obs_api.py:80` |  |  |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| IngestionPage | GET /api/obs/ingestion | http | `frontend/src/obs/IngestionPage.jsx:37` | found (useObsQuery) |
| OcrPage | GET /api/obs/ocr | http | `frontend/src/obs/OcrPage.jsx:58` | found (useObsQuery) |
| RagPage | GET /api/obs/rag | http | `frontend/src/obs/RagPage.jsx:55` | found (useObsQuery) |
| ToolsPage | GET /api/obs/tools | http | `frontend/src/obs/ToolsPage.jsx:17` | found (useObsQuery) |

