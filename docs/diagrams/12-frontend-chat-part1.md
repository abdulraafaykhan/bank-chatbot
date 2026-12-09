# D12a. Frontend: the chat page and the API routes it calls

A green box is a component, hook or helper with its file and line. A thick arrow is a fetch to a route found in the code (helper name on the arrow); a thin arrow is an import. The router in main.jsx sends / to the chat and /observability/* to the dashboard. Part 1 of 4: Pages, components and hooks. A dashed box leads to another part; the Table tab lists each hand-off.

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
    n0["route /: ChatPage<br/>frontend/src/chat/ChatPage.jsx:17"]
    n1["route /observability/*:<br/>ObsApp<br/>frontend/src/obs/ObsApp.jsx:79"]
    n2["api<br/>frontend/src/api.js:6"]
    n3["Attachments.jsx<br/>frontend/src/chat/Attachments.jsx:1"]
    n4["Composer<br/>frontend/src/chat/Composer.jsx:14"]
    n5["Header<br/>frontend/src/chat/Header.jsx:11"]
  end
  to_p2(["continues in part 2: Pages,<br/>components and hooks<br/>frontend/src/chat/Lightbox.jsx:9"])
  from_p2(["comes from part 2: Pages,<br/>components and hooks<br/>frontend/src/chat/Lightbox.jsx:9"])
  n3 -->|"imports"| n2
  n0 -->|"imports"| n4
  n0 -->|"imports"| n5
  n0 -->|"imports"| to_p2
  n0 -->|"imports"| to_p2
  n0 -->|"imports"| to_p2
  n0 -->|"imports"| to_p2
  n4 -->|"imports"| n3
  from_p2 -->|"imports"| n2
  from_p2 -->|"imports"| n3
  from_p2 -->|"imports"| n2
  from_p2 -->|"imports"| n0
  class n0,n1,n2,n3,n4,n5 code
  class to_p2,from_p2 stub
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| route /: ChatPage | `frontend/src/chat/ChatPage.jsx:17` |  |  |
| route /observability/*: ObsApp | `frontend/src/obs/ObsApp.jsx:79` |  | /observability/*: asks for the admin token once (kept in memory only), then shows the shell and the pages. |
| api | `frontend/src/api.js:6` |  | A new tab gets its own ID; the cookie identifies the shared browser session. |
| Attachments.jsx | `frontend/src/chat/Attachments.jsx:1` |  |  |
| Composer | `frontend/src/chat/Composer.jsx:14` |  | It is disabled only after the server has ended the chat. |
| Header | `frontend/src/chat/Header.jsx:11` |  | Wordmark, login chip, live token counter, theme toggle and menu. |
| continues in part 2: Pages, components and hooks | `frontend/src/chat/Lightbox.jsx:9` |  | These arrows continue in part 2. |
| comes from part 2: Pages, components and hooks | `frontend/src/chat/Lightbox.jsx:9` |  | These arrows come from part 2. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| Attachments.jsx | api | flow |  | not a call (order or data flow) |
| route /: ChatPage | Composer | flow |  | not a call (order or data flow) |
| route /: ChatPage | Header | flow |  | not a call (order or data flow) |
| route /: ChatPage | continues in part 2: Pages, components and hooks | flow |  | not a call (order or data flow) |
| route /: ChatPage | continues in part 2: Pages, components and hooks | flow |  | not a call (order or data flow) |
| route /: ChatPage | continues in part 2: Pages, components and hooks | flow |  | not a call (order or data flow) |
| route /: ChatPage | continues in part 2: Pages, components and hooks | flow |  | not a call (order or data flow) |
| Composer | Attachments.jsx | flow |  | not a call (order or data flow) |
| comes from part 2: Pages, components and hooks | api | flow |  | not a call (order or data flow) |
| comes from part 2: Pages, components and hooks | Attachments.jsx | flow |  | not a call (order or data flow) |
| comes from part 2: Pages, components and hooks | api | flow |  | not a call (order or data flow) |
| comes from part 2: Pages, components and hooks | route /: ChatPage | flow |  | not a call (order or data flow) |

## Hand-offs between parts

| From | Arrow | To | Where |
|---|---|---|---|
| route /: ChatPage | imports | Lightbox | part 2 |
| route /: ChatPage | imports | frontend/src/chat/Message.jsx | part 2 |
| route /: ChatPage | imports | SourcePanel | part 2 |
| route /: ChatPage | imports | useChat | part 2 |
| Lightbox (part 2) | imports | api | this part |
| frontend/src/chat/Message.jsx (part 2) | imports | frontend/src/chat/Attachments.jsx | this part |
| useChat (part 2) | imports | api | this part |
| frontend/src/main.jsx (part 2) | imports | route /: ChatPage | this part |
