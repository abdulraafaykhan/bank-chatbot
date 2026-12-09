# D10f. Data: traces, spans, events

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
    col_obs_traces[("obs_traces<br/>app/db.py:108")]
    col_obs_spans[("obs_spans<br/>app/db.py:114")]
    col_obs_events[("obs_events<br/>app/db.py:119")]
  end
  subgraph g1["Functions"]
    direction LR
    fn_app_obs_files_py__retrieval_detail["retrieval_detail<br/>app/obs_files.py:123"]
    fn_app_obs_files_py__retrievals["retrievals<br/>app/obs_files.py:58"]
    fn_app_obs_queries_py__Query_traces["Query.traces<br/>app/obs_queries.py:159"]
    fn_app_obs_queries_py__Query_spans["Query.spans<br/>app/obs_queries.py:170"]
    fn_app_obs_queries_py__Query_trace_filter["Query.trace_filter<br/>app/obs_queries.py:135"]
    fn_app_obs_queries_py__ingestion["ingestion<br/>app/obs_queries.py:712"]
    fn_app_obs_queries_py__trace_detail["trace_detail<br/>app/obs_queries.py:441"]
    fn_eval_live_py__LivePipeline__send["LivePipeline._send<br/>eval/live.py:206"]
  end
  fn_app_obs_files_py__retrieval_detail -.->|"r"| col_obs_traces
  fn_app_obs_files_py__retrievals -.->|"r"| col_obs_traces
  fn_app_obs_queries_py__Query_traces -.->|"r"| col_obs_traces
  fn_app_obs_files_py__retrieval_detail -.->|"r"| col_obs_spans
  fn_app_obs_queries_py__Query_spans -.->|"r"| col_obs_spans
  fn_app_obs_queries_py__Query_trace_filter -.->|"r"| col_obs_spans
  fn_app_obs_queries_py__ingestion -.->|"r"| col_obs_events
  fn_app_obs_queries_py__trace_detail -.->|"r"| col_obs_events
  fn_eval_live_py__LivePipeline__send -.->|"r"| col_obs_events
  class fn_app_obs_files_py__retrieval_detail,fn_app_obs_files_py__retrievals,fn_app_obs_queries_py__Query_traces,fn_app_obs_queries_py__Query_spans,fn_app_obs_queries_py__Query_trace_filter,fn_app_obs_queries_py__ingestion,fn_app_obs_queries_py__trace_detail,fn_eval_live_py__LivePipeline__send code
  class col_obs_traces,col_obs_spans,col_obs_events data
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| obs_traces | `app/db.py:108` |  | MongoDB collection |
| obs_spans | `app/db.py:114` |  | MongoDB collection |
| obs_events | `app/db.py:119` |  | MongoDB collection |
| retrieval_detail | `app/obs_files.py:123` |  | {trace {trace_id, started_at, session_id, user_message, assistant_message}, searches}. |
| retrievals | `app/obs_files.py:58` |  | {meta, items, next_cursor, cards, total}, one item per retrieved chunk, newest search first. |
| Query.traces | `app/obs_queries.py:159` |  |  |
| Query.spans | `app/obs_queries.py:170` |  |  |
| Query.trace_filter | `app/obs_queries.py:135` |  |  |
| ingestion | `app/obs_queries.py:712` |  | {meta, jobs, stage_timings, failures, stuck, uploads} |
| trace_detail | `app/obs_queries.py:441` |  | {trace, why, markers, conversation, spans, events, tools_shown, limits} |
| LivePipeline._send | `eval/live.py:206` |  |  |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| retrieval_detail | obs_traces | data | `app/obs_files.py:129` | found (read) |
| retrievals | obs_traces | data | `app/obs_files.py:67` | found (read) |
| Query.traces | obs_traces | data | `app/obs_queries.py:160` | found (read) |
| retrieval_detail | obs_spans | data | `app/obs_files.py:132` | found (read) |
| Query.spans | obs_spans | data | `app/obs_queries.py:178` | found (read) |
| Query.trace_filter | obs_spans | data | `app/obs_queries.py:155` | found (read) |
| ingestion | obs_events | data | `app/obs_queries.py:751` | found (read) |
| trace_detail | obs_events | data | `app/obs_queries.py:454` | found (read) |
| LivePipeline._send | obs_events | data | `eval/live.py:227` | found (read) |

## All readers and writers

| Collection | Mode | Function | File:line |
|---|---|---|---|
| obs_traces | r | `retrievals` | `app/obs_files.py:67` |
| obs_traces | r | `retrieval_detail` | `app/obs_files.py:129` |
| obs_traces | r | `Query.traces` | `app/obs_queries.py:160` |
| obs_traces | r | `trace_detail` | `app/obs_queries.py:450` |
| obs_traces | r | `session_detail` | `app/obs_queries.py:507` |
| obs_traces | r | `LivePipeline._trace` | `eval/live.py:193` |
| obs_traces | ref | `MongoSource.trace_facts` | `eval/report.py:196` |
| obs_spans | r | `retrieval_detail` | `app/obs_files.py:132` |
| obs_spans | r | `Query.trace_filter` | `app/obs_queries.py:155` |
| obs_spans | r | `Query.spans` | `app/obs_queries.py:178` |
| obs_spans | r | `trace_detail` | `app/obs_queries.py:453` |
| obs_spans | r | `LivePipeline._send` | `eval/live.py:222` |
| obs_events | r | `trace_detail` | `app/obs_queries.py:454` |
| obs_events | r | `ingestion` | `app/obs_queries.py:751` |
| obs_events | r | `LivePipeline._send` | `eval/live.py:227` |
| obs_events | ref | `MongoSource.trace_facts` | `eval/report.py:197` |
