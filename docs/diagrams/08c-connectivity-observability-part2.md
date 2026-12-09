# D8c. Connectivity: logging, observability and eval API

One box per module with its purpose (the first line of its docstring). An arrow is an import inside this part; its label is the number of function-to-function call edges found between the two modules (exact or inferred; name-only guesses are left out). Imports to and from modules outside this part are listed in the Table tab. Part 2 of 2: Dashboard and eval API.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart LR
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  m_app_obs_api_py["obs_api.py<br/>app/obs_api.py:1"]
  m_app_obs_queries_py["obs_queries.py<br/>app/obs_queries.py:1"]
  m_app_eval_api_py["eval_api.py<br/>app/eval_api.py:1"]
  m_app_eval_queries_py["eval_queries.py<br/>app/eval_queries.py:1"]
  m_app_eval_store_py["eval_store.py<br/>app/eval_store.py:1"]
  m_app_eval_api_py -->|"7 calls"| m_app_eval_queries_py
  m_app_eval_api_py --> m_app_eval_store_py
  m_app_eval_api_py --> m_app_obs_api_py
  m_app_eval_queries_py -->|"1 calls"| m_app_obs_queries_py
  m_app_obs_api_py --> m_app_eval_store_py
  m_app_obs_api_py -->|"3 calls"| m_app_obs_queries_py
  class m_app_obs_api_py,m_app_obs_queries_py,m_app_eval_api_py,m_app_eval_queries_py,m_app_eval_store_py code
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| obs_api.py | `app/obs_api.py:1` |  | Read-only observability routes (docs/08 section 6, CLAUDE.md rule 14). |
| obs_queries.py | `app/obs_queries.py:1` |  | Read-only aggregation behind /api/obs/* (docs/08 sections 6 and 7). |
| eval_api.py | `app/eval_api.py:1` |  | Read-only evaluation routes under /api/eval (CLAUDE.md rule 14 applies as for /api/obs). |
| eval_queries.py | `app/eval_queries.py:1` |  | Read-only queries over evaluation results: eval_runs, eval_case_results and eval_ocr_results (the eval database, see app/eval_store.py). |
| eval_store.py | `app/eval_store.py:1` |  | Read-only access to the evaluation database from the running app. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| eval_api.py | eval_queries.py | import | `app/eval_api.py:11` | found (import) |
| eval_api.py | eval_store.py | import | `app/eval_api.py:13` | found (import) |
| eval_api.py | obs_api.py | import | `app/eval_api.py:14` | found (import) |
| eval_queries.py | obs_queries.py | import | `app/eval_queries.py:10` | found (import) |
| obs_api.py | eval_store.py | import | `app/obs_api.py:17` | found (import) |
| obs_api.py | obs_queries.py | import | `app/obs_api.py:15` | found (import) |

## Imports outside this part

| Module | Imports (calls found) | Imported by (calls found) |
|---|---|---|
| `app/obs_api.py` | `app/config.py` (1), `app/ingest/store.py` (1), `app/obs_files.py` (4), `app/previews.py` (1) | `app/obs_api.py`, `app/obs_api.py` |
| `app/obs_queries.py` | `app/config.py` (13), `app/llm.py` (1), `app/log.py` (1), `app/obs.py` (7) | `app/obs_queries.py` (13) |
| `app/eval_api.py` | `app/config.py`, `eval/config.py` (1) | `app/eval_api.py`, `app/eval_api.py` |
| `app/eval_queries.py` | `eval/calibration.py` (1), `eval/diff.py` (2), `eval/metrics.py` (1) | none |
| `app/eval_store.py` | `app/db.py` (1), `eval/config.py` (1) | none |
