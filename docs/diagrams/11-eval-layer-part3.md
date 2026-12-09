# D11. Eval layer: cases, runner, pipeline, checks, judge, metrics, database, API, page

An eval run drives the real app in process on a separate database whose name ends in _eval; code checks mark most answers and the Jev judge marks three questions code cannot. Runs start from the command line only; the page and API read. Part 3 of 4: Metrics, results and readers. A box that appears in several parts is the same function.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart TB
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  execute["execute<br/>eval/run.py:61"]
  metrics["compute_all<br/>eval/metrics.py:188"]
  totals["totals<br/>eval/runner.py:217"]
  runs[("eval_runs<br/>eval/live.py:51")]
  results[("eval_case_results<br/>eval/live.py:52")]
  diff["diff_runs<br/>eval/diff.py:20"]
  report["build_report<br/>eval/report.py:145"]
  kappa["kappa_report<br/>eval/calibration.py:70"]
  queries["runs<br/>app/eval_queries.py:82"]
  api["GET /api/eval/runs<br/>app/eval_api.py:31"]
  page["EvaluationPage (RunsTab and<br/>the other tabs)<br/>frontend/src/obs/EvaluationPage.jsx:35"]
  execute -->|"compute_all"| metrics
  execute -->|"totals"| totals
  execute -->|"start_run and finish_run"| runs
  runs -->|"two runs"| diff
  results -->|"failing cases"| report
  runs -->|"read-only"| queries
  api -->|"runs"| queries
  page ==>|"useEvalQuery"| api
  class execute,metrics,totals,diff,report,kappa,queries,api,page code
  class runs,results data
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| execute | `eval/run.py:61` | `config/eval.yaml:9` budget_usd | Opens the eval database, builds the pipeline and the judge, runs, stores. |
| compute_all | `eval/metrics.py:188` | `config/eval.yaml:35` metrics.hit_k | Overall, by group and by intent. |
| totals | `eval/runner.py:217` |  | Pass rate, review list, tokens and shadow cost. |
| eval_runs | `eval/live.py:51` |  | MongoDB collection |
| eval_case_results | `eval/live.py:52` |  | MongoDB collection |
| diff_runs | `eval/diff.py:20` |  | Cases newly failing or passing, and metrics that moved. |
| build_report | `eval/report.py:145` |  | Failing and needs-review cases, masked. |
| kappa_report | `eval/calibration.py:70` | `config/eval.yaml:39` calibration.sample_size | Cohen's kappa between your labels and Jev. |
| runs | `app/eval_queries.py:82` |  | Reads the eval database through a read-only store. |
| GET /api/eval/runs | `app/eval_api.py:31` |  | Read-only routes under /api/eval, behind the admin token. |
| EvaluationPage (RunsTab and the other tabs) | `frontend/src/obs/EvaluationPage.jsx:35` |  | Runs, run detail, compare, judge and OCR tabs. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| execute | compute_all | flow |  | not a call (order or data flow) |
| execute | totals | flow |  | not a call (order or data flow) |
| execute | eval_runs | flow |  | not a call (order or data flow) |
| eval_runs | diff_runs | flow |  | not a call (order or data flow) |
| eval_case_results | build_report | flow |  | not a call (order or data flow) |
| eval_runs | runs | flow |  | not a call (order or data flow) |
| GET /api/eval/runs | runs | flow |  | not a call (order or data flow) |
| EvaluationPage (RunsTab and the other tabs) | GET /api/eval/runs | http | `frontend/src/obs/EvaluationPage.jsx:36` | found (useEvalQuery) |

