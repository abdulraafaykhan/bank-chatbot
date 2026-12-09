# D9. Reliability and cost: breaker, model chain, limits, budgets, retries

Failed attempts (429, 400, 413, timeouts) are attempts, never reasoning steps or tool calls. A model that answered 429 is skipped until its cooldown ends; each limit is a config key and each stop leaves a reason code. Part 4 of 4: Caps on searches, tools and repair. A box that appears in several parts is the same function.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart LR
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  dispatch["BoundTool._dispatch<br/>app/tools/registry.py:129"]
  blocked["Registry.search_blocked<br/>app/tools/registry.py:238"]
  fit["Registry.fit<br/>app/tools/registry.py:248"]
  conclude["Runner._conclude<br/>app/agent.py:532"]
  repair["Runner._repair<br/>app/agent.py:334"]
  dispatch -->|"search_blocked"| blocked
  dispatch -->|"fit"| fit
  conclude -->|"failed number or<br/>citation check"| repair
  class dispatch,blocked,fit,conclude,repair code
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| BoundTool._dispatch | `app/tools/registry.py:129` | `config/settings.yaml:55` agent.max_tool_calls<br>`config/settings.yaml:60` agent.tool_retry | Tool call and invalid-argument limits. |
| Registry.search_blocked | `app/tools/registry.py:238` | `config/settings.yaml:121` retrieval.max_searches_per_turn<br>`config/settings.yaml:125` retrieval.repeat_query_similarity | A third search or a repeated query is refused. |
| Registry.fit | `app/tools/registry.py:248` | `config/settings.yaml:122` retrieval.max_passages_per_turn<br>`config/settings.yaml:123` retrieval.turn_context_tokens | Passages are trimmed to the per-turn context budget. |
| Runner._conclude | `app/agent.py:532` |  | After the model answered: limits, no-match decline, number and citation check, repair, guard. |
| Runner._repair | `app/agent.py:334` |  | Repair trimming: only the failing sentence and the passages it cites are sent. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| BoundTool._dispatch | Registry.search_blocked | call | `app/tools/registry.py:152` | found (inferred) |
| BoundTool._dispatch | Registry.fit | call | `app/tools/registry.py:174` | found (inferred) |
| Runner._conclude | Runner._repair | call | `app/agent.py:581` | found (exact) |

