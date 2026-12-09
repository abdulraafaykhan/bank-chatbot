# D7. Tool map: every tool, where it is registered, who may call it

All tools are registered in Registry._build. Registry.visible decides which ones a model is shown for the session's login and request state; the tools in observability.account_tools also re-check the verified session when they run (BoundTool._dispatch), so visibility is never the only guard. Part 5 of 5: Service requests.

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
    flow["Verified, request open<br/>app/tools/registry.py:301"]
    acct("account_tools<br/>config/observability.yaml:27")
    dispatch["BoundTool._dispatch<br/>app/tools/registry.py:129"]
  end
  subgraph g1["Tools"]
    direction LR
    t_chequebook_set_slots["chequebook_set_slots<br/>app/tools/registry.py:327"]
    t_debit_card_set_slots["debit_card_set_slots<br/>app/tools/registry.py:328"]
    t_flow_status["flow_status<br/>app/tools/registry.py:329"]
    t_flow_summary["flow_summary<br/>app/tools/registry.py:330"]
    t_flow_cancel["flow_cancel<br/>app/tools/registry.py:331"]
  end
  subgraph g2["What each tool runs"]
    direction LR
    c_app_tools_registry_py__Registry_set_slots["Registry.set_slots<br/>app/tools/registry.py:343"]
    c_app_flows_py__Flows_status["Flows.status<br/>app/flows.py:39"]
    c_app_flows_py__Flows_summary["Flows.summary<br/>app/flows.py:119"]
    c_app_flows_py__Flows_cancel["Flows.cancel<br/>app/flows.py:51"]
  end
  build -->|"registers"| t_chequebook_set_slots
  verified -->|"sees"| t_chequebook_set_slots
  acct -.->|"login re-checked"| t_chequebook_set_slots
  build -->|"registers"| t_debit_card_set_slots
  verified -->|"sees"| t_debit_card_set_slots
  acct -.->|"login re-checked"| t_debit_card_set_slots
  build -->|"registers"| t_flow_status
  flow -->|"sees"| t_flow_status
  acct -.->|"login re-checked"| t_flow_status
  build -->|"registers"| t_flow_summary
  flow -->|"sees"| t_flow_summary
  build -->|"registers"| t_flow_cancel
  flow -->|"sees"| t_flow_cancel
  t_chequebook_set_slots -->|"runs"| c_app_tools_registry_py__Registry_set_slots
  t_debit_card_set_slots -->|"runs"| c_app_tools_registry_py__Registry_set_slots
  t_flow_status -->|"runs"| c_app_flows_py__Flows_status
  t_flow_summary -->|"runs"| c_app_flows_py__Flows_summary
  t_flow_cancel -->|"runs"| c_app_flows_py__Flows_cancel
  class build,verified,flow,dispatch,t_chequebook_set_slots,t_debit_card_set_slots,t_flow_status,t_flow_summary,t_flow_cancel,c_app_tools_registry_py__Registry_set_slots,c_app_flows_py__Flows_status,c_app_flows_py__Flows_summary,c_app_flows_py__Flows_cancel code
  class acct config
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| Registry._build | `app/tools/registry.py:314` |  | The registration table. |
| Verified, no open request | `app/tools/registry.py:301` |  | Public tools except start_authentication, plus account tools and the service tools named in the message. |
| Verified, request open | `app/tools/registry.py:301` |  | Knowledge search, flow tools and escalation; EMI and rates only while collecting. |
| account_tools | `config/observability.yaml:27` | `account_tools` | Tools that re-check login at run time. |
| BoundTool._dispatch | `app/tools/registry.py:129` |  | Checks login, visibility, replay, call limit, schema, search caps, then audits. |
| chequebook_set_slots | `app/tools/registry.py:327` |  |  |
| debit_card_set_slots | `app/tools/registry.py:328` |  |  |
| flow_status | `app/tools/registry.py:329` |  |  |
| flow_summary | `app/tools/registry.py:330` |  |  |
| flow_cancel | `app/tools/registry.py:331` |  |  |
| Registry.set_slots | `app/tools/registry.py:343` |  |  |
| Flows.status | `app/flows.py:39` |  |  |
| Flows.summary | `app/flows.py:119` |  |  |
| Flows.cancel | `app/flows.py:51` |  |  |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| Registry._build | chequebook_set_slots | flow |  | not a call (order or data flow) |
| Verified, no open request | chequebook_set_slots | flow |  | not a call (order or data flow) |
| account_tools | chequebook_set_slots | cfg |  | declared |
| Registry._build | debit_card_set_slots | flow |  | not a call (order or data flow) |
| Verified, no open request | debit_card_set_slots | flow |  | not a call (order or data flow) |
| account_tools | debit_card_set_slots | cfg |  | declared |
| Registry._build | flow_status | flow |  | not a call (order or data flow) |
| Verified, request open | flow_status | flow |  | not a call (order or data flow) |
| account_tools | flow_status | cfg |  | declared |
| Registry._build | flow_summary | flow |  | not a call (order or data flow) |
| Verified, request open | flow_summary | flow |  | not a call (order or data flow) |
| Registry._build | flow_cancel | flow |  | not a call (order or data flow) |
| Verified, request open | flow_cancel | flow |  | not a call (order or data flow) |
| chequebook_set_slots | Registry.set_slots | flow |  | not a call (order or data flow) |
| debit_card_set_slots | Registry.set_slots | flow |  | not a call (order or data flow) |
| flow_status | Flows.status | flow |  | not a call (order or data flow) |
| flow_summary | Flows.summary | flow |  | not a call (order or data flow) |
| flow_cancel | Flows.cancel | flow |  | not a call (order or data flow) |

