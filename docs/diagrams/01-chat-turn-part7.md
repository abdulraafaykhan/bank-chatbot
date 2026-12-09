# D1. One chat turn end to end

A customer message from the browser to the stored trace, in seven parts that read in order. Each box is a function with its file and line; the numbered arrows run in order, and a note at the top and bottom of a part names the arrow that joins it to its neighbours. Steps 1 to 11 and 13 answer in code (or with one model call that has no tools); step 12 is the only tool loop. Part 7 of 7: Trace and response to the browser.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
sequenceDiagram
  autonumber
  box rgb(209,250,229)
    participant trace as log.trace<br/>app/log.py:165
  end
  box rgb(229,231,235)
    participant writer as obs_* collections<br/>(Writer.put)<br/>app/obs.py:117
  end
  box rgb(209,250,229)
    participant tl as API.turn_locked<br/>app/api.py:171
    participant route as API.turn (POST /api/chat)<br/>app/api.py:155
    participant msg as AssistantMessage<br/>frontend/src/chat/Message.jsx:29
  end
  Note over trace: from part 6: the turn is finished
  trace->>writer: queued, flushed in a thread
  tl-->>route: JSON: reply, options, actions
  route-->>msg: shown in the chat
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| log.trace | `app/log.py:165` |  | Trace fields, spans and events go to a non-blocking queue. |
| obs_* collections (Writer.put) | `app/obs.py:117` |  | Queued writes to obs_traces, obs_spans, obs_events. |
| API.turn_locked | `app/api.py:171` | `config/settings.yaml:72` uploads.max_files_per_message | Attachment count, duplicate request id, then the Chat turn, then the JSON response. |
| API.turn (POST /api/chat) | `app/api.py:155` |  | Route table in API.__init__; opens the token meter scope. |
| AssistantMessage | `frontend/src/chat/Message.jsx:29` |  | Renders the reply, options, buttons and sources. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| log.trace | obs_* collections (Writer.put) | flow |  | not a call (order or data flow) |
| API.turn_locked | API.turn (POST /api/chat) | return |  | not a call (order or data flow) |
| API.turn (POST /api/chat) | AssistantMessage | return |  | not a call (order or data flow) |

