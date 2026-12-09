# D10b. Data: transactions, requests, audit log

A grey box is a collection (file:line is its index definition in app/db.py, or its first use). A green box is a function that reads (r), writes (w) or both. The diagram shows up to 3 functions per collection; the complete list is in the Table tab.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart LR
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  subgraph g0["Collections"]
    direction LR
    col_transactions[("transactions<br/>app/db.py:66")]
    col_requests[("requests<br/>app/db.py:72")]
    col_audit_log[("audit_log<br/>app/db.py:76")]
  end
  subgraph g1["Functions"]
    direction LR
    fn_app_tools_registry_py__Registry_statement["Registry.statement<br/>app/tools/registry.py:362"]
    fn_app_flows_py__Flows_submit["Flows.submit<br/>app/flows.py:150"]
    fn_app_flows_py__Flows_set_slots["Flows.set_slots<br/>app/flows.py:63"]
    fn_app_handoff_py__create_handoff["create_handoff<br/>app/handoff.py:11"]
    fn_app_session_py__Sessions_audit["Sessions.audit<br/>app/session.py:47"]
    fn_app_tools_registry_py__BoundTool__dispatch["BoundTool._dispatch<br/>app/tools/registry.py:129"]
  end
  fn_app_tools_registry_py__Registry_statement -.->|"r"| col_transactions
  fn_app_flows_py__Flows_submit -.->|"rw"| col_requests
  fn_app_flows_py__Flows_set_slots -.->|"r"| col_requests
  fn_app_handoff_py__create_handoff -.->|"w"| col_requests
  fn_app_flows_py__Flows_submit -.->|"w"| col_audit_log
  fn_app_session_py__Sessions_audit -.->|"w"| col_audit_log
  fn_app_tools_registry_py__BoundTool__dispatch -.->|"w"| col_audit_log
  class fn_app_tools_registry_py__Registry_statement,fn_app_flows_py__Flows_submit,fn_app_flows_py__Flows_set_slots,fn_app_handoff_py__create_handoff,fn_app_session_py__Sessions_audit,fn_app_tools_registry_py__BoundTool__dispatch code
  class col_transactions,col_requests,col_audit_log data
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| transactions | `app/db.py:66` |  | MongoDB collection |
| requests | `app/db.py:72` |  | MongoDB collection |
| audit_log | `app/db.py:76` |  | MongoDB collection |
| Registry.statement | `app/tools/registry.py:362` |  |  |
| Flows.submit | `app/flows.py:150` |  |  |
| Flows.set_slots | `app/flows.py:63` |  |  |
| create_handoff | `app/handoff.py:11` |  |  |
| Sessions.audit | `app/session.py:47` |  |  |
| BoundTool._dispatch | `app/tools/registry.py:129` |  |  |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| Registry.statement | transactions | data | `app/tools/registry.py:366` | found (read) |
| Flows.submit | requests | data | `app/flows.py:177` | found (read) |
| Flows.set_slots | requests | data | `app/flows.py:104` | found (read) |
| create_handoff | requests | data | `app/handoff.py:14` | found (write) |
| Flows.submit | audit_log | data | `app/flows.py:189` | found (write) |
| Sessions.audit | audit_log | data | `app/session.py:49` | found (write) |
| BoundTool._dispatch | audit_log | data | `app/tools/registry.py:186` | found (write) |

## All readers and writers

| Collection | Mode | Function | File:line |
|---|---|---|---|
| transactions | r | `Registry.statement` | `app/tools/registry.py:366` |
| requests | r | `Flows.set_slots` | `app/flows.py:104` |
| requests | r | `Flows.submit` | `app/flows.py:177` |
| requests | r | `Flows.submit` | `app/flows.py:173` |
| requests | r | `evaluate` | `scripts/run_gate2.py:83` |
| requests | r | `evaluate` | `scripts/run_gate3.py:103` |
| requests | w | `Flows.submit` | `app/flows.py:172` |
| requests | w | `create_handoff` | `app/handoff.py:14` |
| requests | w | `LivePipeline._prepare_customer` | `eval/live.py:160` |
| requests | w | `LivePipeline._prepare_customer` | `eval/live.py:146` |
| audit_log | r | `evaluate` | `scripts/run_gate2.py:98` |
| audit_log | w | `Flows.submit` | `app/flows.py:189` |
| audit_log | w | `Sessions.audit` | `app/session.py:49` |
| audit_log | w | `BoundTool._dispatch` | `app/tools/registry.py:186` |
