# D12b. Frontend: observability pages and the /api/obs routes they call

A green box is a component, hook or helper with its file and line. A thick arrow is a fetch to a route found in the code (helper name on the arrow); a thin arrow is an import. Every page reads /api/obs/* with the admin token, which the page keeps in memory only. Part 1 of 6: pages 1 to 4.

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
    n0["OverviewPage<br/>frontend/src/obs/OverviewPage.jsx:28"]
    n1["SessionsPage<br/>frontend/src/obs/SessionsPage.jsx:15"]
    n2["TracesPage<br/>frontend/src/obs/TracesPage.jsx:26"]
    n3["LlmPage<br/>frontend/src/obs/LlmPage.jsx:22"]
  end
  subgraph g1["API routes"]
    direction LR
    n4["GET /api/obs/llm<br/>app/obs_api.py:79"]
    n5["GET /api/obs/overview<br/>app/obs_api.py:79"]
    n6["GET /api/obs/sessions<br/>app/obs_api.py:79"]
    n7["GET /api/obs/traces<br/>app/obs_api.py:79"]
  end
  n3 ==>|"useObsQuery"| n4
  n0 ==>|"useObsQuery"| n5
  n1 ==>|"useObsPages"| n6
  n2 ==>|"useObsPages"| n7
  class n0,n1,n2,n3,n4,n5,n6,n7 code
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| OverviewPage | `frontend/src/obs/OverviewPage.jsx:28` |  | Overview: warnings, KPI cards with sparklines, latency and token charts, model share, recent errors and slowest turns. Cards, chart points and rows open the matching traces. |
| SessionsPage | `frontend/src/obs/SessionsPage.jsx:15` |  | Sessions list: start, duration, turns, auth state, tokens, cost, errors, end reason. Rows open the session. |
| TracesPage | `frontend/src/obs/TracesPage.jsx:26` |  | Trace list (turns, ingestion jobs, script runs) newest first. The top-bar filters apply; rows open the trace. |
| LlmPage | `frontend/src/obs/LlmPage.jsx:22` |  | (No first-token latency: calls are not streamed.) |
| GET /api/obs/llm | `app/obs_api.py:79` |  |  |
| GET /api/obs/overview | `app/obs_api.py:79` |  |  |
| GET /api/obs/sessions | `app/obs_api.py:79` |  |  |
| GET /api/obs/traces | `app/obs_api.py:79` |  |  |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| LlmPage | GET /api/obs/llm | http | `frontend/src/obs/LlmPage.jsx:24` | found (useObsQuery) |
| OverviewPage | GET /api/obs/overview | http | `frontend/src/obs/OverviewPage.jsx:30` | found (useObsQuery) |
| SessionsPage | GET /api/obs/sessions | http | `frontend/src/obs/SessionsPage.jsx:16` | found (useObsPages) |
| TracesPage | GET /api/obs/traces | http | `frontend/src/obs/TracesPage.jsx:27` | found (useObsPages) |

