# D10g. Data: observability sessions, documents, previews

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
    col_obs_sessions[("obs_sessions<br/>app/db.py:123")]
    col_obs_documents[("obs_documents<br/>app/db.py:128")]
    col_obs_previews[("obs_previews<br/>app/db.py:133")]
  end
  subgraph g1["Functions"]
    direction LR
    fn_app_obs_queries_py__funnels["funnels<br/>app/obs_queries.py:790"]
    fn_app_obs_queries_py__overview["overview<br/>app/obs_queries.py:229"]
    fn_app_obs_queries_py__session_detail["session_detail<br/>app/obs_queries.py:500"]
    fn_app_previews_py__cleanup["cleanup<br/>app/previews.py:483"]
    fn_app_obs_files_py___names["_names<br/>app/obs_files.py:54"]
    fn_app_obs_files_py__document_detail["document_detail<br/>app/obs_files.py:40"]
    fn_app_previews_py___remember["_remember<br/>app/previews.py:418"]
    fn_app_previews_py___drop_document["_drop_document<br/>app/previews.py:472"]
    fn_app_previews_py___drop_preview["_drop_preview<br/>app/previews.py:461"]
  end
  fn_app_obs_queries_py__funnels -.->|"r"| col_obs_sessions
  fn_app_obs_queries_py__overview -.->|"r"| col_obs_sessions
  fn_app_obs_queries_py__session_detail -.->|"r"| col_obs_sessions
  fn_app_previews_py__cleanup -.->|"rw"| col_obs_documents
  fn_app_obs_files_py___names -.->|"r"| col_obs_documents
  fn_app_obs_files_py__document_detail -.->|"r"| col_obs_documents
  fn_app_previews_py___remember -.->|"rw"| col_obs_previews
  fn_app_previews_py___drop_document -.->|"w"| col_obs_previews
  fn_app_previews_py___drop_preview -.->|"w"| col_obs_previews
  class fn_app_obs_queries_py__funnels,fn_app_obs_queries_py__overview,fn_app_obs_queries_py__session_detail,fn_app_previews_py__cleanup,fn_app_obs_files_py___names,fn_app_obs_files_py__document_detail,fn_app_previews_py___remember,fn_app_previews_py___drop_document,fn_app_previews_py___drop_preview code
  class col_obs_sessions,col_obs_documents,col_obs_previews data
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| obs_sessions | `app/db.py:123` |  | MongoDB collection |
| obs_documents | `app/db.py:128` |  | MongoDB collection |
| obs_previews | `app/db.py:133` |  | MongoDB collection |
| funnels | `app/obs_queries.py:790` |  | {meta, auth, flows, escalations} |
| overview | `app/obs_queries.py:229` |  | {meta, kpis, sparklines, series, model_share, warnings, recent_errors, slowest_turns} |
| session_detail | `app/obs_queries.py:500` |  | {session, turns: [trace_row + assistant_message], timeline: [{at, type, label, trace_id?}], files: [{doc_id, filename, trace_id, status}]} |
| cleanup | `app/previews.py:483` |  | Delete expired customer originals and previews together with their rows, then evict oldest-first while over max_total_mb. |
| _names | `app/obs_files.py:54` |  |  |
| document_detail | `app/obs_files.py:40` |  | {document: document_row, unredacted (a customer's original is shown as uploaded), available (the stored original still exists), pages}. |
| _remember | `app/previews.py:418` |  |  |
| _drop_document | `app/previews.py:472` |  | Delete a customer document's original and every cached preview; the row stays and reads "preview expired". |
| _drop_preview | `app/previews.py:461` |  |  |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| funnels | obs_sessions | data | `app/obs_queries.py:824` | found (read) |
| overview | obs_sessions | data | `app/obs_queries.py:244` | found (read) |
| session_detail | obs_sessions | data | `app/obs_queries.py:503` | found (read) |
| cleanup | obs_documents | data | `app/previews.py:502` | found (read) |
| _names | obs_documents | data | `app/obs_files.py:55` | found (read) |
| document_detail | obs_documents | data | `app/obs_files.py:45` | found (read) |
| _remember | obs_previews | data | `app/previews.py:422` | found (write) |
| _drop_document | obs_previews | data | `app/previews.py:478` | found (write) |
| _drop_preview | obs_previews | data | `app/previews.py:468` | found (write) |

## All readers and writers

| Collection | Mode | Function | File:line |
|---|---|---|---|
| obs_sessions | r | `overview` | `app/obs_queries.py:244` |
| obs_sessions | r | `session_detail` | `app/obs_queries.py:503` |
| obs_sessions | r | `funnels` | `app/obs_queries.py:824` |
| obs_documents | r | `documents` | `app/obs_files.py:34` |
| obs_documents | r | `document_detail` | `app/obs_files.py:45` |
| obs_documents | r | `_names` | `app/obs_files.py:55` |
| obs_documents | r | `retrievals` | `app/obs_files.py:90` |
| obs_documents | r | `retrieval_detail` | `app/obs_files.py:145` |
| obs_documents | r | `get_preview` | `app/previews.py:387` |
| obs_documents | r | `cleanup` | `app/previews.py:502` |
| obs_documents | r | `cleanup` | `app/previews.py:487` |
| obs_documents | r | `clear` | `scripts/seed_traces.py:511` |
| obs_documents | w | `record_document` | `app/previews.py:221` |
| obs_documents | w | `update_status` | `app/previews.py:228` |
| obs_documents | w | `_drop_document` | `app/previews.py:479` |
| obs_documents | w | `cleanup` | `app/previews.py:495` |
| obs_previews | r | `_remember` | `app/previews.py:420` |
| obs_previews | r | `cleanup` | `app/previews.py:498` |
| obs_previews | r | `cleanup` | `app/previews.py:490` |
| obs_previews | w | `_remember` | `app/previews.py:422` |
| obs_previews | w | `_drop_preview` | `app/previews.py:468` |
| obs_previews | w | `_drop_document` | `app/previews.py:478` |
