# D12c. Frontend: the Evaluation page and the /api/eval routes it calls

A green box is a component, hook or helper with its file and line. A thick arrow is a fetch to a route found in the code (helper name on the arrow); a thin arrow is an import. The Evaluation page reads /api/eval/* with the same admin token; runs start only from the command line. Part 1 of 2: pages 1 to 4.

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
    n0["Result<br/>frontend/src/obs/EvalCompare.jsx:24"]
    n1["JudgePanel<br/>frontend/src/obs/EvalJudge.jsx:9"]
    n2["OcrDetail<br/>frontend/src/obs/EvalOcr.jsx:69"]
    n3["OcrTab<br/>frontend/src/obs/EvalOcr.jsx:92"]
  end
  subgraph g1["API routes"]
    direction LR
    n4["GET /api/eval/diff<br/>app/eval_api.py:55"]
    n5["GET<br/>/api/eval/runs/{run_id}/judge<br/>app/eval_api.py:49"]
    n6["GET /api/eval/ocr/{run_id}<br/>app/eval_api.py:67"]
    n7["GET /api/eval/ocr<br/>app/eval_api.py:61"]
  end
  n0 ==>|"useEvalQuery"| n4
  n1 ==>|"useEvalQuery"| n5
  n2 ==>|"useEvalQuery"| n6
  n3 ==>|"useEvalQuery"| n7
  class n0,n1,n2,n3,n4,n5,n6,n7 code
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| Result | `frontend/src/obs/EvalCompare.jsx:24` |  |  |
| JudgePanel | `frontend/src/obs/EvalJudge.jsx:9` |  | Where Jev and plain code were both asked, how often they agreed; what was doubtful or not judged; what the judge cost. |
| OcrDetail | `frontend/src/obs/EvalOcr.jsx:69` |  |  |
| OcrTab | `frontend/src/obs/EvalOcr.jsx:92` |  | The OCR gold-set runs and the selected one. |
| GET /api/eval/diff | `app/eval_api.py:55` |  |  |
| GET /api/eval/runs/{run_id}/judge | `app/eval_api.py:49` |  |  |
| GET /api/eval/ocr/{run_id} | `app/eval_api.py:67` |  |  |
| GET /api/eval/ocr | `app/eval_api.py:61` |  |  |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| Result | GET /api/eval/diff | http | `frontend/src/obs/EvalCompare.jsx:25` | found (useEvalQuery) |
| JudgePanel | GET /api/eval/runs/{run_id}/judge | http | `frontend/src/obs/EvalJudge.jsx:10` | found (useEvalQuery) |
| OcrDetail | GET /api/eval/ocr/{run_id} | http | `frontend/src/obs/EvalOcr.jsx:70` | found (useEvalQuery) |
| OcrTab | GET /api/eval/ocr | http | `frontend/src/obs/EvalOcr.jsx:94` | found (useEvalQuery) |

