# D8d. Connectivity: the eval package and its scripts

One box per module with its purpose (the first line of its docstring). An arrow is an import inside this part; its label is the number of function-to-function call edges found between the two modules (exact or inferred; name-only guesses are left out). Imports to and from modules outside this part are listed in the Table tab. Part 4 of 4: OCR gold set and scripts.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart LR
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  m_eval_ocr_eval_py["ocr_eval.py<br/>eval/ocr_eval.py:1"]
  m_eval_ocr_run_py["ocr_run.py<br/>eval/ocr_run.py:1"]
  m_scripts_eval_validate_cases_py["eval_validate_cases.py<br/>scripts/eval_validate_cases.py:1"]
  m_scripts_seed_eval_py["seed_eval.py<br/>scripts/seed_eval.py:1"]
  m_scripts_eval_make_slips_py["eval_make_slips.py<br/>scripts/eval_make_slips.py:1"]
  m_eval_ocr_run_py -->|"6 calls"| m_eval_ocr_eval_py
  m_scripts_seed_eval_py -->|"2 calls"| m_eval_ocr_eval_py
  class m_eval_ocr_eval_py,m_eval_ocr_run_py,m_scripts_eval_validate_cases_py,m_scripts_seed_eval_py,m_scripts_eval_make_slips_py code
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| ocr_eval.py | `eval/ocr_eval.py:1` |  | Scoring OCR against the gold set: what each field of each slip read as, and whether the app would have caught a wrong value. |
| ocr_run.py | `eval/ocr_run.py:1` |  | python -m eval.ocr_run --ocr-only / --cascade  [--limit N] [--dry-run] |
| eval_validate_cases.py | `scripts/eval_validate_cases.py:1` |  | Check eval/cases/chat_cases.yaml for format errors. Reads files only; no model, network or database calls. |
| seed_eval.py | `scripts/seed_eval.py:1` |  | Fixture data for the Evaluation page: four evaluation runs, their case results, two OCR runs and the traces of the cases that failed. |
| eval_make_slips.py | `scripts/eval_make_slips.py:1` |  | Generate the OCR gold set: fake transaction slips, their degraded copies and eval/ocr/truth.json. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| ocr_run.py | ocr_eval.py | import | `eval/ocr_run.py:17` | found (import) |
| seed_eval.py | ocr_eval.py | import | `scripts/seed_eval.py:22` | found (import) |

## Imports outside this part

| Module | Imports (calls found) | Imported by (calls found) |
|---|---|---|
| `eval/ocr_eval.py` | `app/config.py` (4), `app/ingest/fields.py` (2), `app/ingest/images.py` (3) | none |
| `eval/ocr_run.py` | `app/config.py` (2), `app/db.py` (4), `app/ingest/store.py` (1), `app/llm.py` (2), `eval/config.py` (1), `eval/live.py` (1), `eval/runner.py` (4) | none |
| `scripts/eval_validate_cases.py` | none | `scripts/eval_validate_cases.py` (1) |
| `scripts/seed_eval.py` | `app/db.py` (2), `eval/checks.py` (3), `eval/config.py` (2), `eval/judging.py` (2), `eval/live.py` (1), `eval/metrics.py` (1), `eval/runner.py` (1), `scripts/seed_traces.py` (1) | `scripts/seed_eval.py` (1) |
| `scripts/eval_make_slips.py` | none | none |
