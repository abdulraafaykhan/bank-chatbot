# D12a. Frontend: the chat page and the API routes it calls

A green box is a component, hook or helper with its file and line. A thick arrow is a fetch to a route found in the code (helper name on the arrow); a thin arrow is an import. The router in main.jsx sends / to the chat and /observability/* to the dashboard. Part 4 of 4: API routes. A dashed box leads to another part; the Table tab lists each hand-off.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart LR
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  subgraph g0["API routes"]
    direction LR
    n18["POST /api/session/release<br/>app/api.py:60"]
    n19["POST /api/ui-event<br/>app/api.py:63"]
    n20["POST /api/session<br/>app/api.py:60"]
    n21["GET<br/>/api/upload/{attachment_id}<br/>app/api.py:62"]
    n22["POST /api/upload<br/>app/api.py:61"]
    n23["POST<br/>/api/upload/{attachment_id}/retry<br/>app/api.py:62"]
    n24["POST /api/chat<br/>app/api.py:61"]
  end
  from_p2(["comes from part 2: Pages,<br/>components and hooks<br/>frontend/src/api.js:15"])
  from_p3(["comes from part 3: Pages,<br/>components and hooks<br/>frontend/src/chat/useChat.js:35"])
  from_p2 ==>|"fetch"| n18
  from_p3 ==>|"post"| n19
  from_p3 ==>|"post"| n20
  from_p3 ==>|"api"| n20
  from_p3 ==>|"api"| n20
  from_p3 ==>|"api"| n21
  from_p3 ==>|"api"| n22
  from_p3 ==>|"api"| n21
  from_p3 ==>|"api"| n21
  from_p3 ==>|"post"| n23
  from_p3 ==>|"api"| n21
  from_p3 ==>|"post"| n24
  class n18,n19,n20,n21,n22,n23,n24 code
  class from_p2,from_p3 stub
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| POST /api/session/release | `app/api.py:60` |  |  |
| POST /api/ui-event | `app/api.py:63` |  |  |
| POST /api/session | `app/api.py:60` |  |  |
| GET /api/upload/{attachment_id} | `app/api.py:62` |  |  |
| POST /api/upload | `app/api.py:61` |  |  |
| POST /api/upload/{attachment_id}/retry | `app/api.py:62` |  |  |
| POST /api/chat | `app/api.py:61` |  |  |
| comes from part 2: Pages, components and hooks | `frontend/src/api.js:15` |  | These arrows come from part 2. |
| comes from part 3: Pages, components and hooks | `frontend/src/chat/useChat.js:35` |  | These arrows come from part 3. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| comes from part 2: Pages, components and hooks | POST /api/session/release | http | `frontend/src/api.js:15` | found (fetch) |
| comes from part 3: Pages, components and hooks | POST /api/ui-event | http | `frontend/src/chat/useChat.js:37` | found (post) |
| comes from part 3: Pages, components and hooks | POST /api/session | http |  | declared |
| comes from part 3: Pages, components and hooks | POST /api/session | http |  | declared |
| comes from part 3: Pages, components and hooks | POST /api/session | http |  | declared |
| comes from part 3: Pages, components and hooks | GET /api/upload/{attachment_id} | http |  | declared |
| comes from part 3: Pages, components and hooks | POST /api/upload | http |  | declared |
| comes from part 3: Pages, components and hooks | GET /api/upload/{attachment_id} | http |  | declared |
| comes from part 3: Pages, components and hooks | GET /api/upload/{attachment_id} | http |  | declared |
| comes from part 3: Pages, components and hooks | POST /api/upload/{attachment_id}/retry | http |  | declared |
| comes from part 3: Pages, components and hooks | GET /api/upload/{attachment_id} | http |  | declared |
| comes from part 3: Pages, components and hooks | POST /api/chat | http |  | declared |

## Hand-offs between parts

| From | Arrow | To | Where |
|---|---|---|---|
| releaseTab (part 2) | fetch | route:POST /api/session/release | this part |
| event (part 3) | post | route:POST /api/ui-event | this part |
| start (part 3) | post | route:POST /api/session | this part |
| start (part 3) | api | route:POST /api/session | this part |
| start (part 3) | api | route:GET /api/upload/{attachment_id} | this part |
| attach (part 3) | api | route:POST /api/upload | this part |
| attach (part 3) | api | route:GET /api/upload/{attachment_id} | this part |
| remove (part 3) | api | route:GET /api/upload/{attachment_id} | this part |
| retryFile (part 3) | post | route:POST /api/upload/{attachment_id}/retry | this part |
| pump (part 3) | api | route:GET /api/upload/{attachment_id} | this part |
| pump (part 3) | post | route:POST /api/chat | this part |
