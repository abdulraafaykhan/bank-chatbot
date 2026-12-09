# D7. Tool map: every tool, where it is registered, who may call it

All tools are registered in Registry._build. Registry.visible decides which ones a model is shown for the session's login and request state; the tools in observability.account_tools also re-check the verified session when they run (BoundTool._dispatch), so visibility is never the only guard. Part 4 of 5: Account data.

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
    verified["Verified, no open request<br/>app/tools/registry.py:301"]
    acct("account_tools<br/>config/observability.yaml:27")
    dispatch["BoundTool._dispatch<br/>app/tools/registry.py:129"]
  end
  subgraph g1["Tools"]
    direction LR
    t_get_balance["get_balance<br/>app/tools/registry.py:324"]
    t_get_statement["get_statement<br/>app/tools/registry.py:325"]
    t_get_card_info["get_card_info<br/>app/tools/registry.py:326"]
  end
  subgraph g2["What each tool runs"]
    direction LR
    c_app_tools_registry_py__Registry_balance["Registry.balance<br/>app/tools/registry.py:356"]
    c_app_tools_registry_py__Registry_statement["Registry.statement<br/>app/tools/registry.py:362"]
    c_app_tools_registry_py__Registry_card["Registry.card<br/>app/tools/registry.py:384"]
  end
  build -->|"registers"| t_get_balance
  verified -->|"sees"| t_get_balance
  acct -.->|"login re-checked"| t_get_balance
  build -->|"registers"| t_get_statement
  verified -->|"sees"| t_get_statement
  acct -.->|"login re-checked"| t_get_statement
  build -->|"registers"| t_get_card_info
  verified -->|"sees"| t_get_card_info
  acct -.->|"login re-checked"| t_get_card_info
  t_get_balance -->|"runs"| c_app_tools_registry_py__Registry_balance
  t_get_statement -->|"runs"| c_app_tools_registry_py__Registry_statement
  t_get_card_info -->|"runs"| c_app_tools_registry_py__Registry_card
  class build,verified,dispatch,t_get_balance,t_get_statement,t_get_card_info,c_app_tools_registry_py__Registry_balance,c_app_tools_registry_py__Registry_statement,c_app_tools_registry_py__Registry_card code
  class acct config
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| Registry._build | `app/tools/registry.py:314` |  | The registration table. |
| Verified, no open request | `app/tools/registry.py:301` |  | Public tools except start_authentication, plus account tools and the service tools named in the message. |
| account_tools | `config/observability.yaml:27` | `account_tools` | Tools that re-check login at run time. |
| BoundTool._dispatch | `app/tools/registry.py:129` |  | Checks login, visibility, replay, call limit, schema, search caps, then audits. |
| get_balance | `app/tools/registry.py:324` |  |  |
| get_statement | `app/tools/registry.py:325` |  |  |
| get_card_info | `app/tools/registry.py:326` |  |  |
| Registry.balance | `app/tools/registry.py:356` |  |  |
| Registry.statement | `app/tools/registry.py:362` |  |  |
| Registry.card | `app/tools/registry.py:384` |  |  |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| Registry._build | get_balance | flow |  | not a call (order or data flow) |
| Verified, no open request | get_balance | flow |  | not a call (order or data flow) |
| account_tools | get_balance | cfg |  | declared |
| Registry._build | get_statement | flow |  | not a call (order or data flow) |
| Verified, no open request | get_statement | flow |  | not a call (order or data flow) |
| account_tools | get_statement | cfg |  | declared |
| Registry._build | get_card_info | flow |  | not a call (order or data flow) |
| Verified, no open request | get_card_info | flow |  | not a call (order or data flow) |
| account_tools | get_card_info | cfg |  | declared |
| get_balance | Registry.balance | flow |  | not a call (order or data flow) |
| get_statement | Registry.statement | flow |  | not a call (order or data flow) |
| get_card_info | Registry.card | flow |  | not a call (order or data flow) |

