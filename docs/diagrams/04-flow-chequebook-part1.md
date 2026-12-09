# D4. Flow state machine: Cheque book request

States and questions come from the flow file; the arrows are the code that moves between them (Flows.fast reads each answer, Flows.set_slots checks and stores it, Flows.summary builds the confirmation, Flows.submit runs only after the customer's own "confirm"). Part 1 of 3: Start.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart TB
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  start["Chat._step_flow_start<br/>app/chat.py:353"]
  open["Chat._open_flow<br/>app/chat.py:338"]
  set["Flows.set_slots<br/>app/flows.py:63"]
  next["Flows.next_step<br/>app/flows.py:33"]
  trigger("triggers<br/>config/flows/chequebook.yaml:7")
  ask0("steps[0].question<br/>options: 20 pages, 40 pages, 60<br/>pages<br/>config/flows/chequebook.yaml:14")
  trigger -.->|"phrase matched"| start
  start -->|"_open_flow"| open
  open -->|"set_slots with no values<br/>yet"| set
  set -->|"next_step"| next
  next -->|"first question"| ask0
  class start,open,set,next code
  class trigger,ask0 config
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| Chat._step_flow_start | `app/chat.py:353` |  | Step 5: a verified customer gets the first question, a guest the login prompt. |
| Chat._open_flow | `app/chat.py:338` |  | Opens the request through the same tool the model would use. |
| Flows.set_slots | `app/flows.py:63` |  | Validates each option against the flow file, stores the slot, checks frozen account and duplicates. |
| Flows.next_step | `app/flows.py:33` |  | The first step whose slot is not filled yet. |
| triggers | `config/flows/chequebook.yaml:7` | `triggers` | Phrases that start this request in code. |
| steps[0].question (options: 20 pages, 40 pages, 60 pages) | `config/flows/chequebook.yaml:14` | `steps[0].question` | value `How many pages would you like in your cheque book?` |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| triggers | Chat._step_flow_start | cfg |  | declared |
| Chat._step_flow_start | Chat._open_flow | call | `app/chat.py:360` | found (exact) |
| Chat._open_flow | Flows.set_slots | flow |  | not a call (order or data flow) |
| Flows.set_slots | Flows.next_step | call | `app/flows.py:116` | found (exact) |
| Flows.next_step | steps[0].question | flow |  | not a call (order or data flow) |

