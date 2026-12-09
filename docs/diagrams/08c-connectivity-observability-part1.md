# D8c. Connectivity: logging, observability and eval API

One box per module with its purpose (the first line of its docstring). An arrow is an import inside this part; its label is the number of function-to-function call edges found between the two modules (exact or inferred; name-only guesses are left out). Imports to and from modules outside this part are listed in the Table tab. Part 1 of 2: Logging and traces.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart LR
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  m_app_log_py["log.py<br/>app/log.py:1"]
  m_app_obs_py["obs.py<br/>app/obs.py:1"]
  m_app_usage_py["usage.py<br/>app/usage.py:1"]
  m_app_obs_files_py["obs_files.py<br/>app/obs_files.py:1"]
  m_app_log_py -->|"4 calls"| m_app_obs_py
  m_app_log_py -->|"1 calls"| m_app_usage_py
  m_app_obs_py -->|"2 calls"| m_app_log_py
  m_app_obs_files_py -->|"1 calls"| m_app_log_py
  m_app_usage_py -->|"2 calls"| m_app_log_py
  class m_app_log_py,m_app_obs_py,m_app_usage_py,m_app_obs_files_py code
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| log.py | `app/log.py:1` |  | One masked logging boundary for terminal and rotating JSON output. |
| obs.py | `app/obs.py:1` |  | Observability storage: queued non-blocking writes, price lookup and trace/session summaries. |
| usage.py | `app/usage.py:1` |  | Process-wide token accounting with request context shared by worker threads. |
| obs_files.py | `app/obs_files.py:1` |  | Dashboard queries about files: the documents the system worked on, how well they were read, and where retrieved chunks came from. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| log.py | obs.py | import | `app/log.py:20` | found (import) |
| log.py | usage.py | import | `app/log.py:22` | found (import) |
| obs.py | log.py | import | `app/obs.py:82` | found (import) |
| obs_files.py | log.py | import | `app/obs_files.py:11` | found (import) |
| usage.py | log.py | import | `app/usage.py:94` | found (import) |

## Imports outside this part

| Module | Imports (calls found) | Imported by (calls found) |
|---|---|---|
| `app/log.py` | `app/config.py` (2) | `app/log.py` (38), `app/log.py` (9), `app/log.py` (1), `app/log.py` (31), `app/log.py` (4), `app/log.py` (17), `app/log.py` (1), `app/log.py` (1), `app/log.py` (4), `app/log.py` (1), `app/log.py` (9), `app/log.py` (9), `app/log.py` (5), `app/log.py` (4), `app/log.py` (8), `app/log.py` (1), `app/log.py` (25), `app/log.py` (6), `app/log.py` (1), `app/log.py` (3), `app/log.py` (1), `app/log.py` (7), `app/log.py` (4), `app/log.py` (4), `app/log.py` (15), `app/log.py` (12), `app/log.py` (3), `app/log.py` (5), `app/log.py` (2), `app/log.py`, `app/log.py`, `app/log.py` (1), `app/log.py` (3), `app/log.py` (1), `app/log.py` (1), `app/log.py` (1), `app/log.py` (1), `app/log.py` (2) |
| `app/obs.py` | `app/config.py` (10), `app/db.py` (1) | `app/obs.py` (7), `app/obs.py` (2), `app/obs.py`, `app/obs.py` (7), `app/obs.py`, `app/obs.py` (2), `app/obs.py`, `app/obs.py` (2), `app/obs.py`, `app/obs.py` (2), `app/obs.py` (4) |
| `app/usage.py` | none | `app/usage.py` (1), `app/usage.py` (5), `app/usage.py` (1), `app/usage.py` (2), `app/usage.py` (1), `app/usage.py` (1) |
| `app/obs_files.py` | `app/config.py` (1), `app/locations.py` (3), `app/obs_queries.py` (13), `app/previews.py` (8) | `app/obs_files.py` (4) |
