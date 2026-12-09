# D12a. Frontend: the chat page and the API routes it calls

A green box is a component, hook or helper with its file and line. A thick arrow is a fetch to a route found in the code (helper name on the arrow); a thin arrow is an import. The router in main.jsx sends / to the chat and /observability/* to the dashboard. Part 2 of 4: Pages, components and hooks. A dashed box leads to another part; the Table tab lists each hand-off.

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
    n6["Lightbox<br/>frontend/src/chat/Lightbox.jsx:9"]
    n7["Message.jsx<br/>frontend/src/chat/Message.jsx:1"]
    n8["SourcePanel<br/>frontend/src/chat/SourcePanel.jsx:8"]
    n9["useChat<br/>frontend/src/chat/useChat.js:12"]
    n10["main.jsx<br/>frontend/src/main.jsx:1"]
    n11["releaseTab<br/>frontend/src/api.js:15"]
  end
  from_p1(["comes from part 1: Pages,<br/>components and hooks<br/>frontend/src/chat/ChatPage.jsx:17"])
  to_p1(["continues in part 1: Pages,<br/>components and hooks<br/>frontend/src/api.js:6"])
  to_p4(["continues in part 4: API<br/>routes<br/>app/api.py:60"])
  from_p1 -->|"imports"| n6
  from_p1 -->|"imports"| n7
  from_p1 -->|"imports"| n8
  from_p1 -->|"imports"| n9
  n6 -->|"imports"| to_p1
  n7 -->|"imports"| to_p1
  n9 -->|"imports"| to_p1
  n10 -->|"imports"| to_p1
  n11 ==>|"fetch"| to_p4
  class n6,n7,n8,n9,n10,n11 code
  class from_p1,to_p1,to_p4 stub
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| Lightbox | `frontend/src/chat/Lightbox.jsx:9` |  | Full-size image viewer for a pending or sent image card. Escape or the backdrop closes it. |
| Message.jsx | `frontend/src/chat/Message.jsx:1` |  |  |
| SourcePanel | `frontend/src/chat/SourcePanel.jsx:8` |  | Side panel showing the cited passage, its document name and where it came from. `source` is {n, source} from a citation chip. |
| useChat | `frontend/src/chat/useChat.js:12` |  | The view only renders what this returns. Every user action is also reported to /api/ui-event. |
| main.jsx | `frontend/src/main.jsx:1` |  |  |
| releaseTab | `frontend/src/api.js:15` |  | A closed tab cannot send a normal request; a beacon survives unload so the next tab can take over at once. |
| comes from part 1: Pages, components and hooks | `frontend/src/chat/ChatPage.jsx:17` |  | These arrows come from part 1. |
| continues in part 1: Pages, components and hooks | `frontend/src/api.js:6` |  | These arrows continue in part 1. |
| continues in part 4: API routes | `app/api.py:60` |  | These arrows continue in part 4. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| comes from part 1: Pages, components and hooks | Lightbox | flow |  | not a call (order or data flow) |
| comes from part 1: Pages, components and hooks | Message.jsx | flow |  | not a call (order or data flow) |
| comes from part 1: Pages, components and hooks | SourcePanel | flow |  | not a call (order or data flow) |
| comes from part 1: Pages, components and hooks | useChat | flow |  | not a call (order or data flow) |
| Lightbox | continues in part 1: Pages, components and hooks | flow |  | not a call (order or data flow) |
| Message.jsx | continues in part 1: Pages, components and hooks | flow |  | not a call (order or data flow) |
| useChat | continues in part 1: Pages, components and hooks | flow |  | not a call (order or data flow) |
| main.jsx | continues in part 1: Pages, components and hooks | flow |  | not a call (order or data flow) |
| releaseTab | continues in part 4: API routes | http | `frontend/src/api.js:15` | found (fetch) |

## Hand-offs between parts

| From | Arrow | To | Where |
|---|---|---|---|
| route /: ChatPage (part 1) | imports | Lightbox | this part |
| route /: ChatPage (part 1) | imports | frontend/src/chat/Message.jsx | this part |
| route /: ChatPage (part 1) | imports | SourcePanel | this part |
| route /: ChatPage (part 1) | imports | useChat | this part |
| Lightbox | imports | api | part 1 |
| frontend/src/chat/Message.jsx | imports | frontend/src/chat/Attachments.jsx | part 1 |
| useChat | imports | api | part 1 |
| frontend/src/main.jsx | imports | route /: ChatPage | part 1 |
| releaseTab | fetch | route:POST /api/session/release | part 4 |
