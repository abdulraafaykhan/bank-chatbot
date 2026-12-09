# D8a. Connectivity: core chat, agent, session, tools

One box per module with its purpose (the first line of its docstring). An arrow is an import inside this part; its label is the number of function-to-function call edges found between the two modules (exact or inferred; name-only guesses are left out). Imports to and from modules outside this part are listed in the Table tab. Part 3 of 3: API and platform.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart LR
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  m_app_api_py["api.py<br/>app/api.py:1"]
  m_app_main_py["main.py<br/>app/main.py:1"]
  m_app_config_py["config.py<br/>app/config.py:1"]
  m_app_db_py["db.py<br/>app/db.py:1"]
  m_app_llm_py["llm.py<br/>app/llm.py:1"]
  m_app_ingest_store_py["store.py<br/>app/ingest/store.py:1"]
  m_app_ingest_models_py["models.py<br/>app/ingest/models.py:1"]
  m_app_api_py -->|"11 calls"| m_app_config_py
  m_app_api_py -->|"6 calls"| m_app_ingest_models_py
  m_app_db_py -->|"6 calls"| m_app_config_py
  m_app_ingest_store_py -->|"8 calls"| m_app_db_py
  m_app_llm_py -->|"6 calls"| m_app_config_py
  m_app_llm_py -->|"1 calls"| m_app_db_py
  m_app_main_py -->|"10 calls"| m_app_api_py
  m_app_main_py -->|"4 calls"| m_app_config_py
  m_app_main_py -->|"3 calls"| m_app_db_py
  m_app_main_py -->|"1 calls"| m_app_ingest_models_py
  m_app_main_py -->|"1 calls"| m_app_llm_py
  class m_app_api_py,m_app_main_py,m_app_config_py,m_app_db_py,m_app_llm_py,m_app_ingest_store_py,m_app_ingest_models_py code
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| api.py | `app/api.py:1` |  | Session-bound HTTP boundary; database identity never comes from a model. |
| main.py | `app/main.py:1` |  | Application factory, startup checks and production UI serving. |
| config.py | `app/config.py:1` |  | Validated, cached configuration; credentials never enter printable settings. |
| db.py | `app/db.py:1` |  | One shared MongoDB client and the project's index definitions. |
| llm.py | `app/llm.py:1` |  | Provider calls, fallback, PII boundary and atomic daily quota reservation. |
| store.py | `app/ingest/store.py:1` |  | Logged MongoDB operations shared by ingestion, retrieval and cleanup. |
| models.py | `app/ingest/models.py:1` |  | The shared parser element format and document metadata. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| api.py | config.py | import | `app/api.py:13` | found (import) |
| api.py | models.py | import | `app/api.py:14` | found (import) |
| db.py | config.py | import | `app/db.py:9` | found (import) |
| store.py | db.py | import | `app/ingest/store.py:3` | found (import) |
| llm.py | config.py | import | `app/llm.py:18` | found (import) |
| llm.py | db.py | import | `app/llm.py:19` | found (import) |
| main.py | api.py | import | `app/main.py:126` | found (import) |
| main.py | config.py | import | `app/main.py:14` | found (import) |
| main.py | db.py | import | `app/main.py:15` | found (import) |
| main.py | models.py | import | `app/main.py:16` | found (import) |
| main.py | llm.py | import | `app/main.py:17` | found (import) |

## Imports outside this part

| Module | Imports (calls found) | Imported by (calls found) |
|---|---|---|
| `app/api.py` | `app/ingest/validation.py`, `app/log.py` (9), `app/prepass.py` (1), `app/session.py` (5), `app/usage.py` (5) | none |
| `app/main.py` | `app/chat.py` (1), `app/eval_api.py`, `app/log.py` (6), `app/obs.py`, `app/obs_api.py`, `app/uploads.py` (4), `app/usage.py` (2) | `app/main.py` (1), `app/main.py` (1), `app/main.py` (1) |
| `app/config.py` | none | `app/config.py` (16), `app/config.py` (2), `app/config.py` (27), `app/config.py`, `app/config.py` (11), `app/config.py` (2), `app/config.py` (5), `app/config.py` (1), `app/config.py` (4), `app/config.py` (1), `app/config.py` (6), `app/config.py` (7), `app/config.py` (4), `app/config.py` (1), `app/config.py` (2), `app/config.py` (3), `app/config.py` (2), `app/config.py` (10), `app/config.py` (1), `app/config.py` (1), `app/config.py` (13), `app/config.py` (3), `app/config.py` (13), `app/config.py` (3), `app/config.py` (10), `app/config.py` (14), `app/config.py` (1), `app/config.py` (14), `app/config.py` (8), `app/config.py` (4), `app/config.py` (4), `app/config.py` (4), `app/config.py` (2), `app/config.py` (1), `app/config.py` (3), `app/config.py` (1), `app/config.py` (1), `app/config.py` (1), `app/config.py`, `app/config.py`, `app/config.py` (1), `app/config.py` (1), `app/config.py` (1), `app/config.py`, `app/config.py` (1), `app/config.py` (1), `app/config.py` (3), `app/config.py` (2), `app/config.py`, `app/config.py`, `app/config.py` (2), `app/config.py` (1) |
| `app/db.py` | `app/log.py` (4) | `app/db.py` (1), `app/db.py` (1), `app/db.py` (2), `app/db.py` (1), `app/db.py` (7), `app/db.py` (4), `app/db.py`, `app/db.py` (1), `app/db.py`, `app/db.py` (2), `app/db.py` (1), `app/db.py` (2), `app/db.py` (3), `app/db.py` (1), `app/db.py` (1), `app/db.py` (1), `app/db.py` (1), `app/db.py` (1), `app/db.py` (3), `app/db.py` (2), `app/db.py` (3) |
| `app/llm.py` | `app/log.py` (25), `app/obs.py` (2), `app/usage.py` (1), `app/vision.py` (4) | `app/llm.py` (8), `app/llm.py` (3), `app/llm.py` (10), `app/llm.py` (1), `app/llm.py` (1), `app/llm.py`, `app/llm.py`, `app/llm.py` (2), `app/llm.py`, `app/llm.py` (1), `app/llm.py` (1), `app/llm.py` (1), `app/llm.py` (1), `app/llm.py` (1) |
| `app/ingest/store.py` | `app/log.py` (8) | `app/ingest/store.py` (4), `app/ingest/store.py` (10), `app/ingest/store.py` (1), `app/ingest/store.py` (9), `app/ingest/store.py` (9), `app/ingest/store.py` (20), `app/ingest/store.py`, `app/ingest/store.py` (1), `app/ingest/store.py` (7), `app/ingest/store.py` (4), `app/ingest/store.py` (1), `app/ingest/store.py` (3), `app/ingest/store.py` (5), `app/ingest/store.py` (5) |
| `app/ingest/models.py` | none | `app/ingest/models.py` (1), `app/ingest/models.py` (3), `app/ingest/models.py` (5), `app/ingest/models.py` (1), `app/ingest/models.py` (4), `app/ingest/models.py` (2), `app/ingest/models.py` (3), `app/ingest/models.py` (3), `app/ingest/models.py` (8), `app/ingest/models.py` (4), `app/ingest/models.py` (3), `app/ingest/models.py` (1), `app/ingest/models.py` (8), `app/ingest/models.py` (4), `app/ingest/models.py` (1), `app/ingest/models.py` (12), `app/ingest/models.py` (1), `app/ingest/models.py` (1), `app/ingest/models.py` (3), `app/ingest/models.py` (3), `app/ingest/models.py`, `app/ingest/models.py` (3), `app/ingest/models.py` (1), `app/ingest/models.py` (3) |
