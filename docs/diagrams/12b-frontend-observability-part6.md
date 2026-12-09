# D12b. Frontend: observability pages and the /api/obs routes they call

A green box is a component, hook or helper with its file and line. A thick arrow is a fetch to a route found in the code (helper name on the arrow); a thin arrow is an import. Every page reads /api/obs/* with the admin token, which the page keeps in memory only. Part 6 of 6: pages 21 to 22.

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
    n0["SessionDetailPage<br/>frontend/src/obs/SessionsPage.jsx:35"]
    n1["obsPreview<br/>frontend/src/obs/obsApi.js:23"]
  end
  subgraph g1["API routes"]
    direction LR
    n2["GET<br/>/api/obs/previews/{preview_id}<br/>app/obs_api.py:101"]
    n3["GET<br/>/api/obs/sessions/{session_id}<br/>app/obs_api.py:130"]
  end
  n1 ==>|"fetch"| n2
  n0 ==>|"useObsDetail"| n3
  class n0,n1,n2,n3 code
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| SessionDetailPage | `frontend/src/obs/SessionsPage.jsx:35` |  | One session: totals, the conversation timeline with auth, flow and upload markers, per-turn tokens and latency, files, and links to each trace. |
| obsPreview | `frontend/src/obs/obsApi.js:23` |  | for an object URL, and a table or text preview as JSON. A 410 means the stored copy is gone: `reason` is 'expired' or 'off'. |
| GET /api/obs/previews/{preview_id} | `app/obs_api.py:101` |  |  |
| GET /api/obs/sessions/{session_id} | `app/obs_api.py:130` |  |  |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| obsPreview | GET /api/obs/previews/{preview_id} | http | `frontend/src/obs/obsApi.js:24` | found (fetch) |
| SessionDetailPage | GET /api/obs/sessions/{session_id} | http | `frontend/src/obs/SessionsPage.jsx:37` | found (useObsDetail) |

