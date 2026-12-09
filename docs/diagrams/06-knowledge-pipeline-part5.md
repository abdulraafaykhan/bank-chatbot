# D6. Knowledge pipeline (step 13): from the question to a checked answer

Retrieval runs in code with absolute relevance gates. The model sees the passages and writes one short answer; code then checks every number and citation, repairs or quotes the source, and strips internal wording. Part 5 of 5: Service options and rates (code shortcuts). A dashed box leads to another part; the Table tab lists each hand-off.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart TB
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  subgraph g0["Service options and rates (code shortcuts)"]
    direction TB
    facts["Chat._step_facts<br/>app/chat.py:511"]
    factsdoc["build_facts<br/>app/ingest/facts.py:30"]
    rate["lookup_rate<br/>app/rag.py:425"]
  end
  facts -->|"same facts"| factsdoc
  class facts,factsdoc,rate code
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| Chat._step_facts | `app/chat.py:511` | `config/router.yaml:57` facts.slot_words | Step 10: service option questions answered from config/flows. |
| build_facts | `app/ingest/facts.py:30` | `config/knowledge.yaml:84` facts.file | The same text is ingested as a facts document so the knowledge path finds it too. |
| lookup_rate | `app/rag.py:425` | `config/knowledge.yaml:115` messages.rate_line | Exact rate rows; a tenure or segment not listed is said, not replaced. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| Chat._step_facts | build_facts | flow |  | not a call (order or data flow) |

