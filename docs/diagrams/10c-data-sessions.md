# D10c. Data: sessions, pending actions, quota usage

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
    col_sessions[("sessions<br/>app/db.py:70")]
    col_pending_actions[("pending_actions<br/>app/db.py:71")]
    col_quota_usage[("quota_usage<br/>app/db.py:100")]
  end
  subgraph g1["Functions"]
    direction LR
    fn_app_api_py__API_owned["API.owned<br/>app/api.py:67"]
    fn_app_api_py__API_session["API.session<br/>app/api.py:117"]
    fn_app_api_py__API_turn_locked["API.turn_locked<br/>app/api.py:171"]
    fn_app_flows_py__Flows_submit["Flows.submit<br/>app/flows.py:150"]
    fn_app_flows_py__Flows_cancel["Flows.cancel<br/>app/flows.py:51"]
    fn_app_flows_py__Flows_fast["Flows.fast<br/>app/flows.py:195"]
    fn_app_llm_py__QuotaGuard___init__["QuotaGuard.__init__<br/>app/llm.py:62"]
    fn_app_obs_queries_py__quota_rows["quota_rows<br/>app/obs_queries.py:215"]
    fn_scripts_report_gate2_py__main["main<br/>scripts/report_gate2.py:15"]
  end
  fn_app_api_py__API_owned -.->|"rw"| col_sessions
  fn_app_api_py__API_session -.->|"rw"| col_sessions
  fn_app_api_py__API_turn_locked -.->|"rw"| col_sessions
  fn_app_flows_py__Flows_submit -.->|"rw"| col_pending_actions
  fn_app_flows_py__Flows_cancel -.->|"w"| col_pending_actions
  fn_app_flows_py__Flows_fast -.->|"w"| col_pending_actions
  fn_app_llm_py__QuotaGuard___init__ -.->|"uses"| col_quota_usage
  fn_app_obs_queries_py__quota_rows -.->|"r"| col_quota_usage
  fn_scripts_report_gate2_py__main -.->|"r"| col_quota_usage
  class fn_app_api_py__API_owned,fn_app_api_py__API_session,fn_app_api_py__API_turn_locked,fn_app_flows_py__Flows_submit,fn_app_flows_py__Flows_cancel,fn_app_flows_py__Flows_fast,fn_app_llm_py__QuotaGuard___init__,fn_app_obs_queries_py__quota_rows,fn_scripts_report_gate2_py__main code
  class col_sessions,col_pending_actions,col_quota_usage data
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| sessions | `app/db.py:70` |  | MongoDB collection |
| pending_actions | `app/db.py:71` |  | MongoDB collection |
| quota_usage | `app/db.py:100` |  | MongoDB collection |
| API.owned | `app/api.py:67` |  |  |
| API.session | `app/api.py:117` |  |  |
| API.turn_locked | `app/api.py:171` |  |  |
| Flows.submit | `app/flows.py:150` |  |  |
| Flows.cancel | `app/flows.py:51` |  |  |
| Flows.fast | `app/flows.py:195` |  |  |
| QuotaGuard.__init__ | `app/llm.py:62` |  |  |
| quota_rows | `app/obs_queries.py:215` |  | Today's provider request budgets: [{kind, used, budget, remaining, pct}]. |
| main | `scripts/report_gate2.py:15` |  |  |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| API.owned | sessions | data | `app/api.py:82` | found (write) |
| API.session | sessions | data | `app/api.py:138` | found (write) |
| API.turn_locked | sessions | data | `app/api.py:189` | found (write) |
| Flows.submit | pending_actions | data | `app/flows.py:187` | found (write) |
| Flows.cancel | pending_actions | data | `app/flows.py:54` | found (write) |
| Flows.fast | pending_actions | data | `app/flows.py:237` | found (write) |
| QuotaGuard.__init__ | quota_usage | data | `app/llm.py:64` | found (ref) |
| quota_rows | quota_usage | data | `app/obs_queries.py:218` | found (read) |
| main | quota_usage | data | `scripts/report_gate2.py:33` | found (read) |

## All readers and writers

| Collection | Mode | Function | File:line |
|---|---|---|---|
| sessions | r | `API.owned` | `app/api.py:72` |
| sessions | r | `API.session` | `app/api.py:131` |
| sessions | r | `API.session` | `app/api.py:122` |
| sessions | r | `API._metered_turn` | `app/api.py:164` |
| sessions | r | `API.turn_locked` | `app/api.py:182` |
| sessions | r | `Chat.turn_locked` | `app/chat.py:92` |
| sessions | r | `Pipeline.ingest` | `app/ingest/pipeline.py:257` |
| sessions | r | `expire_tab_claims` | `app/main.py:52` |
| sessions | r | `Sessions.load` | `app/session.py:54` |
| sessions | r | `UploadService.cleanup` | `app/uploads.py:277` |
| sessions | r | `token_scope` | `app/usage.py:76` |
| sessions | r | `LivePipeline._flow_state` | `eval/live.py:234` |
| sessions | r | `run` | `scripts/inspect_db.py:64` |
| sessions | r | `evaluate` | `scripts/run_gate3.py:78` |
| sessions | w | `API.owned` | `app/api.py:82` |
| sessions | w | `API.session` | `app/api.py:138` |
| sessions | w | `API.release` | `app/api.py:148` |
| sessions | w | `API.turn_locked` | `app/api.py:189` |
| sessions | w | `API.delete` | `app/api.py:235` |
| sessions | w | `Chat.turn` | `app/chat.py:85` |
| sessions | w | `Store.reserve` | `app/ingest/store.py:54` |
| sessions | w | `Store.reserve` | `app/ingest/store.py:47` |
| sessions | w | `expire_tab_claims` | `app/main.py:54` |
| sessions | w | `Sessions.save` | `app/session.py:45` |
| sessions | w | `Sessions.save` | `app/session.py:41` |
| sessions | w | `Sessions.clear` | `app/session.py:70` |
| sessions | w | `Sessions.lock` | `app/session.py:156` |
| sessions | w | `Sessions.lock` | `app/session.py:150` |
| sessions | w | `UploadService.save` | `app/uploads.py:97` |
| sessions | w | `UploadService.retry` | `app/uploads.py:189` |
| sessions | w | `UploadService._delete_document` | `app/uploads.py:258` |
| sessions | w | `UploadService._delete_document` | `app/uploads.py:248` |
| sessions | w | `TokenMeter.add` | `app/usage.py:54` |
| pending_actions | r | `Flows.submit` | `app/flows.py:156` |
| pending_actions | w | `Flows.cancel` | `app/flows.py:54` |
| pending_actions | w | `Flows.set_slots` | `app/flows.py:107` |
| pending_actions | w | `Flows.summary` | `app/flows.py:144` |
| pending_actions | w | `Flows.submit` | `app/flows.py:187` |
| pending_actions | w | `Flows.fast` | `app/flows.py:237` |
| pending_actions | w | `Flows.fast` | `app/flows.py:232` |
| pending_actions | w | `Sessions.clear` | `app/session.py:69` |
| pending_actions | w | `LivePipeline._prepare_customer` | `eval/live.py:147` |
| quota_usage | r | `quota_rows` | `app/obs_queries.py:218` |
| quota_usage | r | `main` | `scripts/report_gate2.py:33` |
| quota_usage | r | `run_live_gate` | `scripts/run_gate1.py:206` |
| quota_usage | r | `run_live_gate` | `scripts/run_gate1.py:36` |
| quota_usage | ref | `QuotaGuard.__init__` | `app/llm.py:64` |
