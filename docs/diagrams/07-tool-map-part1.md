# D7. Tool map: every tool, where it is registered, who may call it

All tools are registered in Registry._build. Registry.visible decides which ones a model is shown for the session's login and request state; the tools in observability.account_tools also re-check the verified session when they run (BoundTool._dispatch), so visibility is never the only guard. Part 1 of 5: Knowledge and rates.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart LR
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  subgraph g0["Who may see it (Registry.visible)"]
    direction LR
    build["Registry._build<br/>app/tools/registry.py:314"]
    guest["Guest (not verified)<br/>app/tools/registry.py:301"]
    verified["Verified, no open request<br/>app/tools/registry.py:301"]
    flow["Verified, request open<br/>app/tools/registry.py:301"]
  end
  subgraph g1["Tools"]
    direction LR
    t_search_bank_knowledge["search_bank_knowledge<br/>app/tools/registry.py:316"]
    t_lookup_rate["lookup_rate<br/>app/tools/registry.py:320"]
    t_emi_calculator["emi_calculator<br/>app/tools/registry.py:321"]
  end
  subgraph g2["What each tool runs"]
    direction LR
    c_app_rag_py__search_knowledge["search_knowledge<br/>app/rag.py:70"]
    c_app_tools_registry_py__Registry_rate["Registry.rate<br/>app/tools/registry.py:335"]
    c_app_tools_registry_py__Registry_emi["Registry.emi<br/>app/tools/registry.py:412"]
  end
  build -->|"registers"| t_search_bank_knowledge
  guest -->|"sees"| t_search_bank_knowledge
  verified -->|"sees"| t_search_bank_knowledge
  flow -->|"sees"| t_search_bank_knowledge
  build -->|"registers"| t_lookup_rate
  guest -->|"sees"| t_lookup_rate
  verified -->|"sees"| t_lookup_rate
  flow -->|"sees"| t_lookup_rate
  build -->|"registers"| t_emi_calculator
  guest -->|"sees"| t_emi_calculator
  verified -->|"sees"| t_emi_calculator
  flow -->|"sees"| t_emi_calculator
  t_search_bank_knowledge -->|"runs"| c_app_rag_py__search_knowledge
  t_lookup_rate -->|"runs"| c_app_tools_registry_py__Registry_rate
  t_emi_calculator -->|"runs"| c_app_tools_registry_py__Registry_emi
  class build,guest,verified,flow,t_search_bank_knowledge,t_lookup_rate,t_emi_calculator,c_app_rag_py__search_knowledge,c_app_tools_registry_py__Registry_rate,c_app_tools_registry_py__Registry_emi code
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| Registry._build | `app/tools/registry.py:314` |  | The registration table. |
| Guest (not verified) | `app/tools/registry.py:301` |  | Public tools only. |
| Verified, no open request | `app/tools/registry.py:301` |  | Public tools except start_authentication, plus account tools and the service tools named in the message. |
| Verified, request open | `app/tools/registry.py:301` |  | Knowledge search, flow tools and escalation; EMI and rates only while collecting. |
| search_bank_knowledge | `app/tools/registry.py:316` |  |  |
| lookup_rate | `app/tools/registry.py:320` |  |  |
| emi_calculator | `app/tools/registry.py:321` |  |  |
| search_knowledge | `app/rag.py:70` |  |  |
| Registry.rate | `app/tools/registry.py:335` |  | The tenure and segment the customer named in this message win over the model's arguments: a lookup never ignores them. |
| Registry.emi | `app/tools/registry.py:412` |  |  |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| Registry._build | search_bank_knowledge | flow |  | not a call (order or data flow) |
| Guest (not verified) | search_bank_knowledge | flow |  | not a call (order or data flow) |
| Verified, no open request | search_bank_knowledge | flow |  | not a call (order or data flow) |
| Verified, request open | search_bank_knowledge | flow |  | not a call (order or data flow) |
| Registry._build | lookup_rate | flow |  | not a call (order or data flow) |
| Guest (not verified) | lookup_rate | flow |  | not a call (order or data flow) |
| Verified, no open request | lookup_rate | flow |  | not a call (order or data flow) |
| Verified, request open | lookup_rate | flow |  | not a call (order or data flow) |
| Registry._build | emi_calculator | flow |  | not a call (order or data flow) |
| Guest (not verified) | emi_calculator | flow |  | not a call (order or data flow) |
| Verified, no open request | emi_calculator | flow |  | not a call (order or data flow) |
| Verified, request open | emi_calculator | flow |  | not a call (order or data flow) |
| search_bank_knowledge | search_knowledge | flow |  | not a call (order or data flow) |
| lookup_rate | Registry.rate | flow |  | not a call (order or data flow) |
| emi_calculator | Registry.emi | flow |  | not a call (order or data flow) |

