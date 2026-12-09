# D11. Eval layer: cases, runner, pipeline, checks, judge, metrics, database, API, page

An eval run drives the real app in process on a separate database whose name ends in _eval; code checks mark most answers and the Jev judge marks three questions code cannot. Runs start from the command line only; the page and API read. Part 4 of 4: OCR gold set. A box that appears in several parts is the same function.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart TB
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  slips["generate<br/>scripts/eval_make_slips.py:114"]
  ocrrun["execute<br/>eval/ocr_run.py:155"]
  ocrscore["score_image<br/>eval/ocr_eval.py:60"]
  ocrdb[("eval_ocr_results<br/>app/eval_queries.py:220")]
  slips -->|"images and truth.json"| ocrrun
  ocrrun -->|"score_image"| ocrscore
  ocrrun -->|"save"| ocrdb
  class slips,ocrrun,ocrscore code
  class ocrdb data
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| generate | `scripts/eval_make_slips.py:114` |  | 20 invented slips x 6 degradations with a truth file. |
| execute | `eval/ocr_run.py:155` | `config/eval.yaml:45` ocr.default_limit<br>`config/eval.yaml:46` ocr.vlm_reserve | OCR-only (free) or the full cascade on a balanced set; keeps vision calls in reserve. |
| score_image | `eval/ocr_eval.py:60` |  | Five buckets per field; silent wrong is the number to watch. |
| eval_ocr_results | `app/eval_queries.py:220` |  | MongoDB collection |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| generate | execute | flow |  | not a call (order or data flow) |
| execute | score_image | call | `eval/ocr_run.py:180` | found via run_extractor |
| execute | eval_ocr_results | flow |  | not a call (order or data flow) |

