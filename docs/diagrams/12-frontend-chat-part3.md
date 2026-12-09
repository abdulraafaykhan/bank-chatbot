# D12a. Frontend: the chat page and the API routes it calls

A green box is a component, hook or helper with its file and line. A thick arrow is a fetch to a route found in the code (helper name on the arrow); a thin arrow is an import. The router in main.jsx sends / to the chat and /observability/* to the dashboard. Part 3 of 4: Pages, components and hooks. A dashed box leads to another part; the Table tab lists each hand-off.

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
    n12["attach<br/>frontend/src/chat/useChat.js:92"]
    n13["event<br/>frontend/src/chat/useChat.js:35"]
    n14["pump<br/>frontend/src/chat/useChat.js:149"]
    n15["remove<br/>frontend/src/chat/useChat.js:117"]
    n16["retryFile<br/>frontend/src/chat/useChat.js:131"]
    n17["start<br/>frontend/src/chat/useChat.js:40"]
  end
  to_p4(["continues in part 4: API<br/>routes<br/>app/api.py:63"])
  n13 ==>|"post"| to_p4
  n17 ==>|"post"| to_p4
  n17 ==>|"api"| to_p4
  n17 ==>|"api"| to_p4
  n17 ==>|"api"| to_p4
  n12 ==>|"api"| to_p4
  n12 ==>|"api"| to_p4
  n15 ==>|"api"| to_p4
  n16 ==>|"post"| to_p4
  n14 ==>|"api"| to_p4
  n14 ==>|"post"| to_p4
  class n12,n13,n14,n15,n16,n17 code
  class to_p4 stub
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| attach | `frontend/src/chat/useChat.js:92` |  |  |
| event | `frontend/src/chat/useChat.js:35` |  |  |
| pump | `frontend/src/chat/useChat.js:149` |  |  |
| remove | `frontend/src/chat/useChat.js:117` |  |  |
| retryFile | `frontend/src/chat/useChat.js:131` |  | Retry only the images the reader failed on; the server answers with the card (now Processing) and the poll above settles it. |
| start | `frontend/src/chat/useChat.js:40` |  |  |
| continues in part 4: API routes | `app/api.py:63` |  | These arrows continue in part 4. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| event | continues in part 4: API routes | http | `frontend/src/chat/useChat.js:37` | found (post) |
| start | continues in part 4: API routes | http |  | declared |
| start | continues in part 4: API routes | http |  | declared |
| start | continues in part 4: API routes | http |  | declared |
| start | continues in part 4: API routes | http |  | declared |
| attach | continues in part 4: API routes | http |  | declared |
| attach | continues in part 4: API routes | http |  | declared |
| remove | continues in part 4: API routes | http |  | declared |
| retryFile | continues in part 4: API routes | http |  | declared |
| pump | continues in part 4: API routes | http |  | declared |
| pump | continues in part 4: API routes | http |  | declared |

## Hand-offs between parts

| From | Arrow | To | Where |
|---|---|---|---|
| event | post | route:POST /api/ui-event | part 4 |
| start | post | route:POST /api/session | part 4 |
| start | api | route:POST /api/session | part 4 |
| start | api | route:GET /api/upload/{attachment_id} | part 4 |
| attach | api | route:POST /api/upload | part 4 |
| attach | api | route:GET /api/upload/{attachment_id} | part 4 |
| remove | api | route:GET /api/upload/{attachment_id} | part 4 |
| retryFile | post | route:POST /api/upload/{attachment_id}/retry | part 4 |
| pump | api | route:GET /api/upload/{attachment_id} | part 4 |
| pump | post | route:POST /api/chat | part 4 |
