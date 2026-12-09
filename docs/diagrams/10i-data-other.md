# D10i. Data: OCR results and config snapshots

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
    col_eval_ocr_results[("eval_ocr_results<br/>app/eval_queries.py:220")]
    col_obs_config_snapshots[("obs_config_snapshots<br/>app/db.py:138")]
  end
  subgraph g1["Functions"]
    direction LR
    fn_app_eval_queries_py__ocr_detail["ocr_detail<br/>app/eval_queries.py:230"]
    fn_app_eval_queries_py__ocr_runs["ocr_runs<br/>app/eval_queries.py:218"]
    fn_eval_ocr_run_py__MongoOcrResults___init__["MongoOcrResults.__init__<br/>eval/ocr_run.py:61"]
    fn_app_obs_queries_py__system["system<br/>app/obs_queries.py:904"]
  end
  fn_app_eval_queries_py__ocr_detail -.->|"r"| col_eval_ocr_results
  fn_app_eval_queries_py__ocr_runs -.->|"r"| col_eval_ocr_results
  fn_eval_ocr_run_py__MongoOcrResults___init__ -.->|"uses"| col_eval_ocr_results
  fn_app_obs_queries_py__system -.->|"r"| col_obs_config_snapshots
  class fn_app_eval_queries_py__ocr_detail,fn_app_eval_queries_py__ocr_runs,fn_eval_ocr_run_py__MongoOcrResults___init__,fn_app_obs_queries_py__system code
  class col_eval_ocr_results,col_obs_config_snapshots data
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| eval_ocr_results | `app/eval_queries.py:220` |  | MongoDB collection |
| obs_config_snapshots | `app/db.py:138` |  | MongoDB collection |
| ocr_detail | `app/eval_queries.py:230` |  | {run, modes: {name: metrics}, cut_short, examples}. Metrics per mode: images, overall and by_degradation (buckets, accuracy, flag precision and recall, name CER, amount exact). |
| ocr_runs | `app/eval_queries.py:218` |  | {items: [{run_id, started_at, mode, images, accuracy and silent-wrong per mode, cut_short}]}, newest first. |
| MongoOcrResults.__init__ | `eval/ocr_run.py:61` |  |  |
| system | `app/obs_queries.py:904` |  | {meta, snapshots, db_latency, queue, app} |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| ocr_detail | eval_ocr_results | data | `app/eval_queries.py:236` | found (read) |
| ocr_runs | eval_ocr_results | data | `app/eval_queries.py:220` | found (read) |
| MongoOcrResults.__init__ | eval_ocr_results | data | `eval/ocr_run.py:63` | found (ref) |
| system | obs_config_snapshots | data | `app/obs_queries.py:911` | found (read) |

## All readers and writers

| Collection | Mode | Function | File:line |
|---|---|---|---|
| eval_ocr_results | r | `ocr_runs` | `app/eval_queries.py:220` |
| eval_ocr_results | r | `ocr_detail` | `app/eval_queries.py:236` |
| eval_ocr_results | r | `ocr_detail` | `app/eval_queries.py:232` |
| eval_ocr_results | ref | `MongoOcrResults.__init__` | `eval/ocr_run.py:63` |
| obs_config_snapshots | r | `system` | `app/obs_queries.py:911` |
