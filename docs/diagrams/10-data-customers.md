# D10a. Data: customers, accounts, cards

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
    col_users[("users<br/>app/db.py:63")]
    col_accounts[("accounts<br/>app/db.py:64")]
    col_cards[("cards<br/>app/db.py:65")]
  end
  subgraph g1["Functions"]
    direction LR
    fn_app_agent_py__system_prompt["system_prompt<br/>app/agent.py:189"]
    fn_app_api_py__API_snapshot["API.snapshot<br/>app/api.py:98"]
    fn_app_flows_py__Flows_summary["Flows.summary<br/>app/flows.py:119"]
    fn_app_chat_py__Chat__step_flow["Chat._step_flow<br/>app/chat.py:247"]
    fn_app_flows_py__Flows_set_slots["Flows.set_slots<br/>app/flows.py:63"]
    fn_app_tools_registry_py__Registry_card["Registry.card<br/>app/tools/registry.py:384"]
  end
  fn_app_agent_py__system_prompt -.->|"r"| col_users
  fn_app_api_py__API_snapshot -.->|"r"| col_users
  fn_app_flows_py__Flows_summary -.->|"r"| col_users
  fn_app_api_py__API_snapshot -.->|"r"| col_accounts
  fn_app_chat_py__Chat__step_flow -.->|"r"| col_accounts
  fn_app_flows_py__Flows_set_slots -.->|"r"| col_accounts
  fn_app_tools_registry_py__Registry_card -.->|"r"| col_cards
  class fn_app_agent_py__system_prompt,fn_app_api_py__API_snapshot,fn_app_flows_py__Flows_summary,fn_app_chat_py__Chat__step_flow,fn_app_flows_py__Flows_set_slots,fn_app_tools_registry_py__Registry_card code
  class col_users,col_accounts,col_cards data
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| users | `app/db.py:63` |  | MongoDB collection |
| accounts | `app/db.py:64` |  | MongoDB collection |
| cards | `app/db.py:65` |  | MongoDB collection |
| system_prompt | `app/agent.py:189` |  |  |
| API.snapshot | `app/api.py:98` |  |  |
| Flows.summary | `app/flows.py:119` |  |  |
| Chat._step_flow | `app/chat.py:247` |  | The login code and an open request: both are answered by code without a model, apart from the replay of held messages. |
| Flows.set_slots | `app/flows.py:63` |  |  |
| Registry.card | `app/tools/registry.py:384` |  |  |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| system_prompt | users | data | `app/agent.py:196` | found (read) |
| API.snapshot | users | data | `app/api.py:106` | found (read) |
| Flows.summary | users | data | `app/flows.py:138` | found (read) |
| API.snapshot | accounts | data | `app/api.py:107` | found (read) |
| Chat._step_flow | accounts | data | `app/chat.py:253` | found (read) |
| Flows.set_slots | accounts | data | `app/flows.py:70` | found (read) |
| Registry.card | cards | data | `app/tools/registry.py:388` | found (read) |

## All readers and writers

| Collection | Mode | Function | File:line |
|---|---|---|---|
| users | r | `system_prompt` | `app/agent.py:196` |
| users | r | `API.snapshot` | `app/api.py:106` |
| users | r | `Flows.summary` | `app/flows.py:138` |
| users | r | `Sessions.start` | `app/session.py:120` |
| users | r | `LivePipeline._prepare_customer` | `eval/live.py:158` |
| accounts | r | `API.snapshot` | `app/api.py:107` |
| accounts | r | `Chat._step_flow` | `app/chat.py:253` |
| accounts | r | `Flows.set_slots` | `app/flows.py:70` |
| accounts | r | `Flows.submit` | `app/flows.py:162` |
| accounts | r | `Sessions.start` | `app/session.py:119` |
| accounts | r | `Registry.balance` | `app/tools/registry.py:357` |
| cards | r | `Registry.card` | `app/tools/registry.py:388` |
