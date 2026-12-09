# D12c. Frontend: the Evaluation page and the /api/eval routes it calls

A green box is a component, hook or helper with its file and line. A thick arrow is a fetch to a route found in the code (helper name on the arrow); a thin arrow is an import. The Evaluation page reads /api/eval/* with the same admin token; runs start only from the command line. Part 2 of 2: pages 5 to 7.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart LR
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  subgraph g0["Pages, components and hooks"]
    direction LR
    n0["Cases<br/>frontend/src/obs/EvalRun.jsx:60"]
    n1["RunDetail<br/>frontend/src/obs/EvalRun.jsx:84"]
    n2["RunsTab<br/>frontend/src/obs/EvaluationPage.jsx:35"]
  end
  subgraph g1["API routes"]
    direction LR
    n3["GET<br/>/api/eval/runs/{run_id}/cases<br/>app/eval_api.py:43"]
    n4["GET /api/eval/runs/{run_id}<br/>app/eval_api.py:37"]
    n5["GET /api/eval/runs<br/>app/eval_api.py:31"]
  end
  n0 ==>|"useEvalQuery"| n3
  n1 ==>|"useEvalQuery"| n4
  n2 ==>|"useEvalQuery"| n5
  class n0,n1,n2,n3,n4,n5 code
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| Cases | `frontend/src/obs/EvalRun.jsx:60` |  | The cases of a run: failing by default; each row opens its trace in the observability pages. |
| RunDetail | `frontend/src/obs/EvalRun.jsx:84` |  | One run: what it was, whether it was cut short, the scorecard, the slices and the cases. |
| RunsTab | `frontend/src/obs/EvaluationPage.jsx:35` |  |  |
| GET /api/eval/runs/{run_id}/cases | `app/eval_api.py:43` |  |  |
| GET /api/eval/runs/{run_id} | `app/eval_api.py:37` |  |  |
| GET /api/eval/runs | `app/eval_api.py:31` |  |  |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| Cases | GET /api/eval/runs/{run_id}/cases | http | `frontend/src/obs/EvalRun.jsx:62` | found (useEvalQuery) |
| RunDetail | GET /api/eval/runs/{run_id} | http | `frontend/src/obs/EvalRun.jsx:85` | found (useEvalQuery) |
| RunsTab | GET /api/eval/runs | http | `frontend/src/obs/EvaluationPage.jsx:36` | found (useEvalQuery) |

