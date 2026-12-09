# D12b. Frontend: observability pages and the /api/obs routes they call

A green box is a component, hook or helper with its file and line. A thick arrow is a fetch to a route found in the code (helper name on the arrow); a thin arrow is an import. Every page reads /api/obs/* with the admin token, which the page keeps in memory only. Part 3 of 6: pages 9 to 12.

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
    n0["FunnelsPage<br/>frontend/src/obs/FunnelsPage.jsx:14"]
    n1["ErrorsPage<br/>frontend/src/obs/ErrorsPage.jsx:8"]
    n2["SecurityPage<br/>frontend/src/obs/SecurityPage.jsx:27"]
    n3["SystemPage<br/>frontend/src/obs/SystemPage.jsx:14"]
  end
  subgraph g1["API routes"]
    direction LR
    n4["GET /api/obs/errors<br/>app/obs_api.py:81"]
    n5["GET /api/obs/funnels<br/>app/obs_api.py:81"]
    n6["GET /api/obs/security<br/>app/obs_api.py:81"]
    n7["GET /api/obs/system<br/>app/obs_api.py:81"]
  end
  n1 ==>|"useObsPages"| n4
  n0 ==>|"useObsQuery"| n5
  n2 ==>|"useObsQuery"| n6
  n3 ==>|"useObsQuery"| n7
  class n0,n1,n2,n3,n4,n5,n6,n7 code
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| FunnelsPage | `frontend/src/obs/FunnelsPage.jsx:14` |  | Funnels: sign-in (started, code sent, verified or failed, held questions replayed) and each flow (opened to submitted), time to complete, escalations. |
| ErrorsPage | `frontend/src/obs/ErrorsPage.jsx:8` |  | Errors: failed spans and failed traces grouped by error type and component, with count, first and last seen, and an example trace. |
| SecurityPage | `frontend/src/obs/SecurityPage.jsx:27` |  | Security and audit: each check with its count, how many turns and tool calls it looked at, and "unavailable" when content storage is off. |
| SystemPage | `frontend/src/obs/SystemPage.jsx:14` |  | System: config snapshots with the diff against the previous one, database latency per collection, the write queue, and app facts. |
| GET /api/obs/errors | `app/obs_api.py:81` |  |  |
| GET /api/obs/funnels | `app/obs_api.py:81` |  |  |
| GET /api/obs/security | `app/obs_api.py:81` |  |  |
| GET /api/obs/system | `app/obs_api.py:81` |  |  |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| ErrorsPage | GET /api/obs/errors | http | `frontend/src/obs/ErrorsPage.jsx:9` | found (useObsPages) |
| FunnelsPage | GET /api/obs/funnels | http | `frontend/src/obs/FunnelsPage.jsx:16` | found (useObsQuery) |
| SecurityPage | GET /api/obs/security | http | `frontend/src/obs/SecurityPage.jsx:28` | found (useObsQuery) |
| SystemPage | GET /api/obs/system | http | `frontend/src/obs/SystemPage.jsx:16` | found (useObsQuery) |

