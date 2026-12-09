# D1. One chat turn end to end

A customer message from the browser to the stored trace, in seven parts that read in order. Each box is a function with its file and line; the numbered arrows run in order, and a note at the top and bottom of a part names the arrow that joins it to its neighbours. Steps 1 to 11 and 13 answer in code (or with one model call that has no tools); step 12 is the only tool loop. Part 6 of 7: Verification, outcome and history.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
sequenceDiagram
  autonumber
  box rgb(209,250,229)
    participant run as Runner.run, Runner.answer<br/>app/agent.py:488
    participant verify as Runner._conclude,<br/>verify.check<br/>app/agent.py:532
    participant chat as Chat._turn<br/>app/chat.py:154
    participant settle as Chat._settle (outcome,<br/>reason)<br/>app/chat.py:68
    participant hist as Chat._history<br/>app/chat.py:592
  end
  Note over run: from parts 4 and 5: the model<br/>replied (or every model failed)
  run->>verify: Runner._conclude: numbers,<br/>citations, repair, guard
  verify-->>run: checked reply, citations
  chat->>settle: outcome, intent, reason codes
  chat->>hist: history words only, session saved
  Note over hist: continues in part 7: trace fields<br/>and the JSON response
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| Runner.run, Runner.answer | `app/agent.py:488` | `config/settings.yaml:54` agent.max_steps | Walks the model chain; answer() is the one-call variant. |
| Runner._conclude, verify.check | `app/agent.py:532` | `config/settings.yaml:185` verify.tolerance_abs | Number and citation check, repair, guard, citations. |
| Chat._turn | `app/chat.py:154` | `config/router.yaml:6` order | Length and empty checks, then the first router step that answers. |
| Chat._settle (outcome, reason) | `app/chat.py:68` |  | Outcome and intent for the dashboard. |
| Chat._history | `app/chat.py:592` |  | Keeps words only; the session is saved after the turn. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| Runner.run, Runner.answer | Runner._conclude, verify.check | call | `app/agent.py:496` | found (exact) |
| Runner._conclude, verify.check | Runner.run, Runner.answer | return |  | not a call (order or data flow) |
| Chat._turn | Chat._settle (outcome, reason) | flow |  | not a call (order or data flow) |
| Chat._turn | Chat._history | call | `app/chat.py:191` | found (exact) |

