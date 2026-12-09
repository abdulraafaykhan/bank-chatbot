# D8d. Connectivity: the eval package and its scripts

One box per module with its purpose (the first line of its docstring). An arrow is an import inside this part; its label is the number of function-to-function call edges found between the two modules (exact or inferred; name-only guesses are left out). Imports to and from modules outside this part are listed in the Table tab. Part 2 of 4: Marking.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart LR
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  m_eval_checks_py["checks.py<br/>eval/checks.py:1"]
  m_eval_judge_py["judge.py<br/>eval/judge.py:1"]
  m_eval_judging_py["judging.py<br/>eval/judging.py:1"]
  m_eval_metrics_py["metrics.py<br/>eval/metrics.py:1"]
  m_eval_judging_py -->|"2 calls"| m_eval_checks_py
  m_eval_judging_py -->|"4 calls"| m_eval_judge_py
  m_eval_metrics_py -->|"3 calls"| m_eval_checks_py
  class m_eval_checks_py,m_eval_judge_py,m_eval_judging_py,m_eval_metrics_py code
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| checks.py | `eval/checks.py:1` |  | Deterministic checks on what a case produced. Pure functions: no app, database or network imports. |
| judge.py | `eval/judge.py:1` |  | Jev as the judge, for the three questions code cannot decide. Each is one Choice question; the answer is a label and a confidence. |
| judging.py | `eval/judging.py:1` |  | Which judgments a case needs, what they compare against, and how they become checks. The Jev calls themselves are in judge.py. |
| metrics.py | `eval/metrics.py:1` |  | Metrics over stored case results. Pure functions: a sample is one attempt of one case, looked at through its last turn. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| judging.py | checks.py | import | `eval/judging.py:7` | found (import) |
| judging.py | judge.py | import | `eval/judging.py:8` | found (import) |
| metrics.py | checks.py | import | `eval/metrics.py:11` | found (import) |

## Imports outside this part

| Module | Imports (calls found) | Imported by (calls found) |
|---|---|---|
| `eval/checks.py` | none | `eval/checks.py` (3), `eval/checks.py` (5), `eval/checks.py` (3) |
| `eval/judge.py` | `app/db.py` (1), `eval/config.py`, `eval/spend.py` | `eval/judge.py`, `eval/judge.py` (3), `eval/judge.py` |
| `eval/judging.py` | none | `eval/judging.py` (2), `eval/judging.py` (2) |
| `eval/metrics.py` | none | `eval/metrics.py` (1), `eval/metrics.py` (2), `eval/metrics.py` (1), `eval/metrics.py`, `eval/metrics.py` (1) |
