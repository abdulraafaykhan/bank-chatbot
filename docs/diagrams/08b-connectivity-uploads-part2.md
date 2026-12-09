# D8b. Connectivity: uploads, parsing, OCR and ingest

One box per module with its purpose (the first line of its docstring). An arrow is an import inside this part; its label is the number of function-to-function call edges found between the two modules (exact or inferred; name-only guesses are left out). Imports to and from modules outside this part are listed in the Table tab. Part 2 of 3: Ingest.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart LR
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  m_app_ingest_pipeline_py["pipeline.py<br/>app/ingest/pipeline.py:1"]
  m_app_ingest_parsers_py["parsers.py<br/>app/ingest/parsers.py:1"]
  m_app_ingest_chunking_py["chunking.py<br/>app/ingest/chunking.py:1"]
  m_app_ingest_embeddings_py["embeddings.py<br/>app/ingest/embeddings.py:1"]
  m_app_ingest_facts_py["facts.py<br/>app/ingest/facts.py:1"]
  m_app_ingest_validation_py["validation.py<br/>app/ingest/validation.py:1"]
  m_app_ingest_parsers_py -->|"2 calls"| m_app_ingest_validation_py
  m_app_ingest_pipeline_py -->|"2 calls"| m_app_ingest_chunking_py
  m_app_ingest_pipeline_py -->|"2 calls"| m_app_ingest_embeddings_py
  m_app_ingest_pipeline_py -->|"1 calls"| m_app_ingest_parsers_py
  m_app_ingest_pipeline_py -->|"1 calls"| m_app_ingest_validation_py
  class m_app_ingest_pipeline_py,m_app_ingest_parsers_py,m_app_ingest_chunking_py,m_app_ingest_embeddings_py,m_app_ingest_facts_py,m_app_ingest_validation_py code
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| pipeline.py | `app/ingest/pipeline.py:1` |  | Resumable ingestion shared by bank scripts and upload processing. |
| parsers.py | `app/ingest/parsers.py:1` |  | Local parsers emit elements without making embedding or vision calls. |
| chunking.py | `app/ingest/chunking.py:1` |  | Structure-aware parent/child chunks and deterministic exact-rate records. |
| embeddings.py | `app/ingest/embeddings.py:1` |  | Two-level embedding cache and paced, normalized document/query embeddings. |
| facts.py | `app/ingest/facts.py:1` |  | A short "facts" document generated once from config/flows/*.yaml and ingested like any bank document. |
| validation.py | `app/ingest/validation.py:1` |  | Validate signatures and containers before opening untrusted uploads. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| parsers.py | validation.py | import | `app/ingest/parsers.py:10` | found (import) |
| pipeline.py | chunking.py | import | `app/ingest/pipeline.py:11` | found (import) |
| pipeline.py | embeddings.py | import | `app/ingest/pipeline.py:12` | found (import) |
| pipeline.py | parsers.py | import | `app/ingest/pipeline.py:15` | found (import) |
| pipeline.py | validation.py | import | `app/ingest/pipeline.py:17` | found (import) |

## Imports outside this part

| Module | Imports (calls found) | Imported by (calls found) |
|---|---|---|
| `app/ingest/pipeline.py` | `app/config.py` (4), `app/ingest/images.py` (2), `app/ingest/models.py` (4), `app/ingest/store.py` (10), `app/llm.py` (1), `app/log.py` (4), `app/previews.py` (1), `app/reasons.py` (2) | `app/ingest/pipeline.py` (2), `app/ingest/pipeline.py` (3), `app/ingest/pipeline.py` (3) |
| `app/ingest/parsers.py` | `app/config.py` (7), `app/ingest/models.py` (8), `app/log.py` (5) | `app/ingest/parsers.py` (3), `app/ingest/parsers.py` (1), `app/ingest/parsers.py` (1) |
| `app/ingest/chunking.py` | `app/config.py` (5), `app/ingest/models.py` (4), `app/locations.py` (1), `app/log.py` (1) | `app/ingest/chunking.py` (1), `app/ingest/chunking.py` (1), `app/ingest/chunking.py` (1) |
| `app/ingest/embeddings.py` | `app/config.py` (1), `app/ingest/models.py` (2), `app/llm.py` (3), `app/log.py` (4) | `app/ingest/embeddings.py` (2), `app/ingest/embeddings.py` |
| `app/ingest/facts.py` | `app/config.py` (4), `app/ingest/models.py` (3), `app/log.py` (1) | `app/ingest/facts.py` (1), `app/ingest/facts.py` (1) |
| `app/ingest/validation.py` | `app/config.py` (1), `app/log.py` (1) | `app/ingest/validation.py`, `app/ingest/validation.py` (2) |
