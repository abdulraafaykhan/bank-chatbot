# D1. One chat turn end to end

A customer message from the browser to the stored trace, in seven parts that read in order. Each box is a function with its file and line; the numbered arrows run in order, and a note at the top and bottom of a part names the arrow that joins it to its neighbours. Steps 1 to 11 and 13 answer in code (or with one model call that has no tools); step 12 is the only tool loop. Part 1 of 7: Browser to the API.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
sequenceDiagram
  autonumber
  box rgb(209,250,229)
    participant ui as Composer (send form)<br/>frontend/src/chat/Composer.jsx:14
    participant hook as useChat.send, then pump<br/>frontend/src/chat/useChat.js:149
    participant route as API.turn (POST /api/chat)<br/>app/api.py:155
    participant mw as request_logging (middleware)<br/>app/main.py:96
    participant owned as API._metered_turn<br/>app/api.py:159
  end
  ui->>hook: submit form or Enter: send()
  hook->>route: post /chat: message, files, request<br/>id
  route->>mw: middleware opens the trace
  route->>owned: _metered_turn
  Note over owned: continues in part 2: Sessions.load<br/>and Sessions.lock
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| Composer (send form) | `frontend/src/chat/Composer.jsx:14` |  | The text box and send button; calls send(). |
| useChat.send, then pump | `frontend/src/chat/useChat.js:149` |  | send() shows the turn and queues it; pump() waits for attached files to be Ready, then POSTs /api/chat. |
| API.turn (POST /api/chat) | `app/api.py:155` |  | Route table in API.__init__; opens the token meter scope. |
| request_logging (middleware) | `app/main.py:96` |  | Opens the trace for POST /api/chat and /api/upload (log.request). |
| API._metered_turn | `app/api.py:159` |  | Cookie and idle check (API.owned), session load, lease lock, then turn_locked. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| Composer (send form) | useChat.send, then pump | flow |  | not a call (order or data flow) |
| useChat.send, then pump | API.turn (POST /api/chat) | http | `frontend/src/chat/useChat.js:167` | found (post) |
| API.turn (POST /api/chat) | request_logging (middleware) | flow |  | not a call (order or data flow) |
| API.turn (POST /api/chat) | API._metered_turn | call | `app/api.py:157` | found (exact) |

