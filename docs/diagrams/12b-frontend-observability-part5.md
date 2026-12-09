# D12b. Frontend: observability pages and the /api/obs routes they call

A green box is a component, hook or helper with its file and line. A thick arrow is a fetch to a route found in the code (helper name on the arrow); a thin arrow is an import. Every page reads /api/obs/* with the admin token, which the page keeps in memory only. Part 5 of 6: pages 17 to 20.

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
    n0["submit<br/>frontend/src/obs/ObsApp.jsx:37"]
    n1["OcrView<br/>frontend/src/obs/OcrView.jsx:79"]
    n2["SearchPanel<br/>frontend/src/obs/RagPage.jsx:20"]
    n3["RetrievedDrawer<br/>frontend/src/obs/RetrievedPage.jsx:48"]
  end
  subgraph g1["API routes"]
    direction LR
    n4["GET /api/obs/system<br/>app/obs_api.py:81"]
    n5["GET<br/>/api/obs/documents/{doc_id}<br/>app/obs_api.py:92"]
    n6["GET<br/>/api/obs/traces/{trace_id}<br/>app/obs_api.py:138"]
    n7["GET<br/>/api/obs/retrievals/{trace_id}<br/>app/obs_api.py:121"]
  end
  n0 ==>|"obsGet"| n4
  n1 ==>|"useObsDetail"| n5
  n2 ==>|"useObsDetail"| n6
  n3 ==>|"useObsDetail"| n7
  class n0,n1,n2,n3,n4,n5,n6,n7 code
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| submit | `frontend/src/obs/ObsApp.jsx:37` |  |  |
| OcrView | `frontend/src/obs/OcrView.jsx:79` |  | The OCR check of one page of a stored document, found by document id (and the extraction, when the page held several images). |
| SearchPanel | `frontend/src/obs/RagPage.jsx:20` |  | The passages behind one search: every hit with its vector and keyword score, rank and whether it was sent to the model. |
| RetrievedDrawer | `frontend/src/obs/RetrievedPage.jsx:48` |  |  |
| GET /api/obs/system | `app/obs_api.py:81` |  |  |
| GET /api/obs/documents/{doc_id} | `app/obs_api.py:92` |  |  |
| GET /api/obs/traces/{trace_id} | `app/obs_api.py:138` |  |  |
| GET /api/obs/retrievals/{trace_id} | `app/obs_api.py:121` |  |  |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| submit | GET /api/obs/system | http | `frontend/src/obs/ObsApp.jsx:39` | found (obsGet) |
| OcrView | GET /api/obs/documents/{doc_id} | http | `frontend/src/obs/OcrView.jsx:80` | found (useObsDetail) |
| SearchPanel | GET /api/obs/traces/{trace_id} | http | `frontend/src/obs/RagPage.jsx:21` | found (useObsDetail) |
| RetrievedDrawer | GET /api/obs/retrievals/{trace_id} | http | `frontend/src/obs/RetrievedPage.jsx:49` | found (useObsDetail) |

