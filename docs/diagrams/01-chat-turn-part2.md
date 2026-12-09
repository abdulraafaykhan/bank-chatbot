# D1. One chat turn end to end

A customer message from the browser to the stored trace, in seven parts that read in order. Each box is a function with its file and line; the numbered arrows run in order, and a note at the top and bottom of a part names the arrow that joins it to its neighbours. Steps 1 to 11 and 13 answer in code (or with one model call that has no tools); step 12 is the only tool loop. Part 2 of 7: Session and turn start.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
sequenceDiagram
  autonumber
  box rgb(209,250,229)
    participant owned as API._metered_turn<br/>app/api.py:159
    participant sess as Sessions.load, Sessions.lock<br/>app/session.py:52
    participant tl as API.turn_locked<br/>app/api.py:171
    participant chat_tl as Chat.turn_locked<br/>app/chat.py:89
    participant chat as Chat._turn<br/>app/chat.py:154
  end
  Note over owned: from part 1
  owned->>sess: Sessions.load, then Sessions.lock
  owned->>tl: turn_locked
  tl->>chat_tl: Chat.turn_locked
  chat_tl->>chat: Chat._turn
  Note over chat: continues in part 3: extract, then<br/>the router
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| API._metered_turn | `app/api.py:159` |  | Cookie and idle check (API.owned), session load, lease lock, then turn_locked. |
| Sessions.load, Sessions.lock | `app/session.py:52` | `config/settings.yaml:47` session.idle_minutes<br>`config/settings.yaml:48` session.lease_seconds | Loads or creates the session; an idle one is deleted; the lease stops two turns at once. |
| API.turn_locked | `app/api.py:171` | `config/settings.yaml:72` uploads.max_files_per_message | Attachment count, duplicate request id, then the Chat turn, then the JSON response. |
| Chat.turn_locked | `app/chat.py:89` |  | Runs the turn, saves the session, writes trace fields. |
| Chat._turn | `app/chat.py:154` | `config/router.yaml:6` order | Length and empty checks, then the first router step that answers. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| API._metered_turn | Sessions.load, Sessions.lock | call | `app/api.py:161` | found (inferred) |
| API._metered_turn | API.turn_locked | call | `app/api.py:165` | found (exact) |
| API.turn_locked | Chat.turn_locked | call | `app/api.py:181` | found (inferred) |
| Chat.turn_locked | Chat._turn | call | `app/chat.py:96` | found (exact) |

