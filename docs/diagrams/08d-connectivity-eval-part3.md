# D8d. Connectivity: the eval package and its scripts

One box per module with its purpose (the first line of its docstring). An arrow is an import inside this part; its label is the number of function-to-function call edges found between the two modules (exact or inferred; name-only guesses are left out). Imports to and from modules outside this part are listed in the Table tab. Part 3 of 4: Reports and calibration.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart LR
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  m_eval_diff_py["diff.py<br/>eval/diff.py:1"]
  m_eval_report_py["report.py<br/>eval/report.py:1"]
  m_eval_calibration_py["calibration.py<br/>eval/calibration.py:1"]
  m_eval_calibrate_py["calibrate.py<br/>eval/calibrate.py:1"]
  m_eval_calibrate_py -->|"2 calls"| m_eval_calibration_py
  class m_eval_diff_py,m_eval_report_py,m_eval_calibration_py,m_eval_calibrate_py code
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| diff.py | `eval/diff.py:1` |  | python -m eval.diff RUN_A RUN_B: which cases started failing or passing between two runs, and how the metrics moved. |
| report.py | `eval/report.py:1` |  | python -m eval.report [RUN_ID] [--failing]: a readable Markdown report of the cases that failed or need review, written to eval/results/RUN_ID.md. |
| calibration.py | `eval/calibration.py:1` |  | Checking the judge against a person: a sample of judged items goes to a CSV, you fill human_label, Cohen's kappa says how far Jev agrees. |
| calibrate.py | `eval/calibrate.py:1` |  | python -m eval.calibrate [--file PATH]: Cohen's kappa between your labels and Jev's, from the filled-in calibration sheet. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| calibrate.py | calibration.py | import | `eval/calibrate.py:5` | found (import) |

## Imports outside this part

| Module | Imports (calls found) | Imported by (calls found) |
|---|---|---|
| `eval/diff.py` | `app/db.py` (2), `eval/config.py` (1), `eval/live.py` (1), `eval/metrics.py` (2) | `eval/diff.py` (2) |
| `eval/report.py` | `app/config.py` (1), `app/db.py`, `app/log.py`, `eval/config.py` (1), `eval/live.py` (1) | none |
| `eval/calibration.py` | `eval/judge.py` | `eval/calibration.py` (1), `eval/calibration.py` (3) |
| `eval/calibrate.py` | `eval/config.py` (1) | none |
