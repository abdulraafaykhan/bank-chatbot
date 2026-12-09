# D12b. Frontend: observability pages and the /api/obs routes they call

A green box is a component, hook or helper with its file and line. A thick arrow is a fetch to a route found in the code (helper name on the arrow); a thin arrow is an import. Every page reads /api/obs/* with the admin token, which the page keeps in memory only. Part 4 of 6: pages 13 to 16.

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
    n0["DocumentsPage<br/>frontend/src/obs/DocumentsPage.jsx:15"]
    n1["RetrievedPage<br/>frontend/src/obs/RetrievedPage.jsx:62"]
    n2["TraceDetailPage<br/>frontend/src/obs/TraceDetailPage.jsx:66"]
    n3["DocumentById<br/>frontend/src/obs/DocumentViewer.jsx:62"]
  end
  subgraph g1["API routes"]
    direction LR
    n4["GET /api/obs/documents<br/>app/obs_api.py:86"]
    n5["GET<br/>/api/obs/documents/{doc_id}<br/>app/obs_api.py:92"]
    n6["GET /api/obs/retrievals<br/>app/obs_api.py:115"]
    n7["GET<br/>/api/obs/traces/{trace_id}<br/>app/obs_api.py:138"]
  end
  n0 ==>|"useObsPages"| n4
  n3 ==>|"useObsDetail"| n5
  n1 ==>|"useObsPages"| n6
  n2 ==>|"useObsDetail"| n7
  class n0,n1,n2,n3,n4,n5,n6,n7 code
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| DocumentsPage | `frontend/src/obs/DocumentsPage.jsx:15` |  | chunks) and when a customer's stored copy expires. A row opens the file: a page strip, the page beside its extracted text, or the OCR check for an image. |
| RetrievedPage | `frontend/src/obs/RetrievedPage.jsx:62` |  | document, location and cited, the most retrieved documents and pages, and the documents never retrieved. A row opens the preview of that exact place. |
| TraceDetailPage | `frontend/src/obs/TraceDetailPage.jsx:66` |  | Log is the stored terminal log; Tools shows what the model could see. The URL keeps ?tab= and ?span= so views can be linked. |
| DocumentById | `frontend/src/obs/DocumentViewer.jsx:62` |  | A stored document by id, as a viewer; used by the documents drawer and the trace Preview tab. |
| GET /api/obs/documents | `app/obs_api.py:86` |  |  |
| GET /api/obs/documents/{doc_id} | `app/obs_api.py:92` |  |  |
| GET /api/obs/retrievals | `app/obs_api.py:115` |  |  |
| GET /api/obs/traces/{trace_id} | `app/obs_api.py:138` |  |  |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| DocumentsPage | GET /api/obs/documents | http | `frontend/src/obs/DocumentsPage.jsx:18` | found (useObsPages) |
| DocumentById | GET /api/obs/documents/{doc_id} | http | `frontend/src/obs/DocumentViewer.jsx:63` | found (useObsDetail) |
| RetrievedPage | GET /api/obs/retrievals | http | `frontend/src/obs/RetrievedPage.jsx:66` | found (useObsPages) |
| TraceDetailPage | GET /api/obs/traces/{trace_id} | http | `frontend/src/obs/TraceDetailPage.jsx:70` | found (useObsDetail) |

