# D7. Tool map: every tool, where it is registered, who may call it

All tools are registered in Registry._build. Registry.visible decides which ones a model is shown for the session's login and request state; the tools in observability.account_tools also re-check the verified session when they run (BoundTool._dispatch), so visibility is never the only guard. Part 2 of 5: Escalation and login.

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
    t_start_authentication["start_authentication<br/>app/tools/registry.py:322"]
    t_escalate_to_human["escalate_to_human<br/>app/tools/registry.py:323"]
  end
  subgraph g2["What each tool runs"]
    direction LR
    c_app_session_py__Sessions_start["Sessions.start<br/>app/session.py:106"]
    c_app_tools_registry_py__Registry_handoff["Registry.handoff<br/>app/tools/registry.py:418"]
  end
  build -->|"registers"| t_start_authentication
  guest -->|"sees"| t_start_authentication
  build -->|"registers"| t_escalate_to_human
  guest -->|"sees"| t_escalate_to_human
  verified -->|"sees"| t_escalate_to_human
  flow -->|"sees"| t_escalate_to_human
  t_start_authentication -->|"runs"| c_app_session_py__Sessions_start
  t_escalate_to_human -->|"runs"| c_app_tools_registry_py__Registry_handoff
  class build,guest,verified,flow,t_start_authentication,t_escalate_to_human,c_app_session_py__Sessions_start,c_app_tools_registry_py__Registry_handoff code
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| Registry._build | `app/tools/registry.py:314` |  | The registration table. |
| Guest (not verified) | `app/tools/registry.py:301` |  | Public tools only. |
| Verified, no open request | `app/tools/registry.py:301` |  | Public tools except start_authentication, plus account tools and the service tools named in the message. |
| Verified, request open | `app/tools/registry.py:301` |  | Knowledge search, flow tools and escalation; EMI and rates only while collecting. |
| start_authentication | `app/tools/registry.py:322` |  |  |
| escalate_to_human | `app/tools/registry.py:323` |  |  |
| Sessions.start | `app/session.py:106` |  |  |
| Registry.handoff | `app/tools/registry.py:418` |  |  |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| Registry._build | start_authentication | flow |  | not a call (order or data flow) |
| Guest (not verified) | start_authentication | flow |  | not a call (order or data flow) |
| Registry._build | escalate_to_human | flow |  | not a call (order or data flow) |
| Guest (not verified) | escalate_to_human | flow |  | not a call (order or data flow) |
| Verified, no open request | escalate_to_human | flow |  | not a call (order or data flow) |
| Verified, request open | escalate_to_human | flow |  | not a call (order or data flow) |
| start_authentication | Sessions.start | flow |  | not a call (order or data flow) |
| escalate_to_human | Registry.handoff | flow |  | not a call (order or data flow) |

