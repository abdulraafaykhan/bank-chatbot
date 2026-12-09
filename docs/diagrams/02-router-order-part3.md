# D2. Router order, steps 1 to 7 of 13

The first step that returns a result wins; a step that returns nothing passes the message on. No model chooses the route (Chat._turn runs the order in config/router.yaml). Each step shows the config key that holds its phrases, one example phrase, the function that builds the reply and the message key the customer sees. This is the first half; the second half is in 02b-router-order-2.md. Part 3 of 3: after the steps. A dashed box leads to another part; the Table tab lists each hand-off.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart LR
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  subgraph g0["after the steps"]
    direction LR
    more["step 8<br/>(02b-router-order-2.md)<br/>app/chat.py:405"]
  end
  class more code
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| step 8 (02b-router-order-2.md) | `app/chat.py:405` |  | Reached when steps 1 to 7 returned nothing. |

