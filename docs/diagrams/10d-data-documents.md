# D10d. Data: documents, sections, chunks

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
    col_documents[("documents<br/>app/db.py:77")]
    col_sections[("sections<br/>app/db.py:82")]
    col_chunks[("chunks<br/>app/db.py:83")]
  end
  subgraph g1["Functions"]
    direction LR
    fn_app_ingest_facts_py__ingest_facts["ingest_facts<br/>app/ingest/facts.py:41"]
    fn_app_ingest_pipeline_py__Pipeline_embed_document["Pipeline.embed_document<br/>app/ingest/pipeline.py:340"]
    fn_app_ingest_pipeline_py__Pipeline_ingest["Pipeline.ingest<br/>app/ingest/pipeline.py:102"]
    fn_app_rag_py___best_sections["_best_sections<br/>app/rag.py:280"]
    fn_app_rag_py__search_knowledge["search_knowledge<br/>app/rag.py:70"]
    fn_app_db_py__index_status["index_status<br/>app/db.py:167"]
  end
  fn_app_ingest_facts_py__ingest_facts -.->|"rw"| col_documents
  fn_app_ingest_pipeline_py__Pipeline_embed_document -.->|"rw"| col_documents
  fn_app_ingest_pipeline_py__Pipeline_ingest -.->|"rw"| col_documents
  fn_app_ingest_pipeline_py__Pipeline_ingest -.->|"w"| col_sections
  fn_app_rag_py___best_sections -.->|"r"| col_sections
  fn_app_rag_py__search_knowledge -.->|"r"| col_sections
  fn_app_ingest_pipeline_py__Pipeline_embed_document -.->|"rw"| col_chunks
  fn_app_ingest_pipeline_py__Pipeline_ingest -.->|"rw"| col_chunks
  fn_app_db_py__index_status -.->|"r"| col_chunks
  class fn_app_ingest_facts_py__ingest_facts,fn_app_ingest_pipeline_py__Pipeline_embed_document,fn_app_ingest_pipeline_py__Pipeline_ingest,fn_app_rag_py___best_sections,fn_app_rag_py__search_knowledge,fn_app_db_py__index_status code
  class col_documents,col_sections,col_chunks data
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| documents | `app/db.py:77` |  | MongoDB collection |
| sections | `app/db.py:82` |  | MongoDB collection |
| chunks | `app/db.py:83` |  | MongoDB collection |
| ingest_facts | `app/ingest/facts.py:41` |  | Skip when the source YAML is unchanged; otherwise replace the old version (its chunks, sections and document row). |
| Pipeline.embed_document | `app/ingest/pipeline.py:340` |  |  |
| Pipeline.ingest | `app/ingest/pipeline.py:102` |  |  |
| _best_sections | `app/rag.py:280` |  | The file's own sections ranked by how much of the question they cover, trimmed to the retrieved-text budget; never the whole file. |
| search_knowledge | `app/rag.py:70` |  |  |
| index_status | `app/db.py:167` |  |  |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| ingest_facts | documents | data | `app/ingest/facts.py:61` | found (write) |
| Pipeline.embed_document | documents | data | `app/ingest/pipeline.py:384` | found (write) |
| Pipeline.ingest | documents | data | `app/ingest/pipeline.py:325` | found (read) |
| Pipeline.ingest | sections | data | `app/ingest/pipeline.py:284` | found (write) |
| _best_sections | sections | data | `app/rag.py:285` | found (read) |
| search_knowledge | sections | data | `app/rag.py:190` | found (read) |
| Pipeline.embed_document | chunks | data | `app/ingest/pipeline.py:359` | found (write) |
| Pipeline.ingest | chunks | data | `app/ingest/pipeline.py:288` | found (write) |
| index_status | chunks | data | `app/db.py:185` | found (read) |

## All readers and writers

| Collection | Mode | Function | File:line |
|---|---|---|---|
| documents | r | `Runner._show_sources` | `app/agent.py:525` |
| documents | r | `API.snapshot` | `app/api.py:100` |
| documents | r | `ingest_facts` | `app/ingest/facts.py:47` |
| documents | r | `Pipeline.ingest` | `app/ingest/pipeline.py:325` |
| documents | r | `Pipeline.ingest` | `app/ingest/pipeline.py:116` |
| documents | r | `Pipeline.embed_document` | `app/ingest/pipeline.py:341` |
| documents | r | `rag` | `app/obs_queries.py:686` |
| documents | r | `ingestion` | `app/obs_queries.py:750` |
| documents | r | `search_knowledge` | `app/rag.py:201` |
| documents | r | `_best_sections` | `app/rag.py:303` |
| documents | r | `Registry.files` | `app/tools/registry.py:396` |
| documents | r | `Registry.delete` | `app/tools/registry.py:406` |
| documents | r | `documents` | `app/upload_view.py:19` |
| documents | r | `UploadService.save` | `app/uploads.py:47` |
| documents | r | `UploadService.process` | `app/uploads.py:126` |
| documents | r | `UploadService._owned` | `app/uploads.py:198` |
| documents | r | `UploadService.cleanup` | `app/uploads.py:299` |
| documents | r | `UploadService.cleanup` | `app/uploads.py:280` |
| documents | r | `UploadService.expire_session` | `app/uploads.py:336` |
| documents | r | `UploadWorker._run` | `app/uploads.py:379` |
| documents | r | `LivePipeline._upload` | `eval/live.py:175` |
| documents | r | `relocate` | `scripts/ingest_bank_docs.py:77` |
| documents | r | `matching_docs` | `scripts/inspect_db.py:40` |
| documents | r | `run` | `scripts/inspect_db.py:70` |
| documents | r | `main` | `scripts/retry_gate1_images.py:36` |
| documents | r | `run_live_gate` | `scripts/run_gate1.py:48` |
| documents | r | `evaluate` | `scripts/run_gate3.py:95` |
| documents | w | `ingest_facts` | `app/ingest/facts.py:61` |
| documents | w | `ingest_facts` | `app/ingest/facts.py:54` |
| documents | w | `Pipeline.save_job` | `app/ingest/pipeline.py:100` |
| documents | w | `Pipeline.ingest` | `app/ingest/pipeline.py:314` |
| documents | w | `Pipeline.ingest` | `app/ingest/pipeline.py:220` |
| documents | w | `Pipeline.ingest` | `app/ingest/pipeline.py:145` |
| documents | w | `Pipeline.embed_document` | `app/ingest/pipeline.py:384` |
| documents | w | `UploadService.save` | `app/uploads.py:93` |
| documents | w | `UploadService._status` | `app/uploads.py:164` |
| documents | w | `UploadService.retry` | `app/uploads.py:193` |
| documents | w | `main` | `scripts/retry_gate1_images.py:53` |
| documents | w | `main` | `scripts/retry_gate1_images.py:42` |
| documents | w | `fixture` | `scripts/run_gate2.py:37` |
| documents | w | `ready` | `scripts/ui_fixture.py:55` |
| documents | w | `partial` | `scripts/ui_fixture.py:62` |
| sections | r | `search_knowledge` | `app/rag.py:190` |
| sections | r | `_best_sections` | `app/rag.py:285` |
| sections | r | `sections` | `app/upload_view.py:104` |
| sections | w | `Pipeline.ingest` | `app/ingest/pipeline.py:284` |
| chunks | r | `index_status` | `app/db.py:185` |
| chunks | r | `Embeddings.embed` | `app/ingest/embeddings.py:36` |
| chunks | r | `Pipeline.ingest` | `app/ingest/pipeline.py:271` |
| chunks | r | `Pipeline.ingest` | `app/ingest/pipeline.py:264` |
| chunks | r | `Pipeline.embed_document` | `app/ingest/pipeline.py:348` |
| chunks | r | `retrieval_detail` | `app/obs_files.py:147` |
| chunks | r | `search_knowledge` | `app/rag.py:159` |
| chunks | r | `search_knowledge` | `app/rag.py:141` |
| chunks | r | `search_knowledge` | `app/rag.py:125` |
| chunks | r | `search_knowledge` | `app/rag.py:117` |
| chunks | r | `render` | `app/upload_view.py:197` |
| chunks | r | `relocate` | `scripts/ingest_bank_docs.py:104` |
| chunks | r | `run` | `scripts/inspect_db.py:77` |
| chunks | r | `run` | `scripts/inspect_db.py:72` |
| chunks | r | `run_live_gate` | `scripts/run_gate1.py:72` |
| chunks | r | `run_live_gate` | `scripts/run_gate1.py:67` |
| chunks | w | `Pipeline.ingest` | `app/ingest/pipeline.py:288` |
| chunks | w | `Pipeline.embed_document` | `app/ingest/pipeline.py:359` |
| chunks | w | `UploadService.retry` | `app/uploads.py:186` |
| chunks | w | `measure` | `scripts/prompt_tokens.py:70` |
| chunks | w | `fixture` | `scripts/run_gate2.py:38` |
