# D8d. Connectivity: the eval package and its scripts

One box per module with its purpose (the first line of its docstring). An arrow is an import inside this part; its label is the number of function-to-function call edges found between the two modules (exact or inferred; name-only guesses are left out). Imports to and from modules outside this part are listed in the Table tab. Part 1 of 4: Run.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart LR
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  m_eval_run_py["run.py<br/>eval/run.py:1"]
  m_eval_runner_py["runner.py<br/>eval/runner.py:1"]
  m_eval_live_py["live.py<br/>eval/live.py:1"]
  m_eval_config_py["config.py<br/>eval/config.py:1"]
  m_eval_spend_py["spend.py<br/>eval/spend.py:1"]
  m_eval_evidence_py["evidence.py<br/>eval/evidence.py:1"]
  m_eval_knowledge_py["knowledge.py<br/>eval/knowledge.py:1"]
  m_eval_knowledge_py --> m_eval_config_py
  m_eval_knowledge_py -->|"4 calls"| m_eval_runner_py
  m_eval_live_py --> m_eval_config_py
  m_eval_live_py -->|"4 calls"| m_eval_evidence_py
  m_eval_live_py -->|"3 calls"| m_eval_knowledge_py
  m_eval_live_py -->|"7 calls"| m_eval_runner_py
  m_eval_run_py -->|"3 calls"| m_eval_config_py
  m_eval_run_py -->|"2 calls"| m_eval_knowledge_py
  m_eval_run_py -->|"4 calls"| m_eval_live_py
  m_eval_run_py -->|"14 calls"| m_eval_runner_py
  m_eval_run_py -->|"1 calls"| m_eval_spend_py
  m_eval_runner_py --> m_eval_config_py
  m_eval_runner_py -->|"3 calls"| m_eval_spend_py
  class m_eval_run_py,m_eval_runner_py,m_eval_live_py,m_eval_config_py,m_eval_spend_py,m_eval_evidence_py,m_eval_knowledge_py code
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| run.py | `eval/run.py:1` |  | python -m eval.run --smoke / --all / --group NAME / --case ID  [--limit N] [--dry-run] [--no-judge] |
| runner.py | `eval/runner.py:1` |  | Runs chat cases through a pipeline, applies the deterministic checks and the Jev judgments, and stores the results. |
| live.py | `eval/live.py:1` |  | The real pipeline: the app's own HTTP routes (session, upload, chat) called in-process on the eval database. |
| config.py | `eval/config.py:1` |  | config/eval.yaml, validated. Kept apart from app settings so the app never reads eval options. |
| spend.py | `eval/spend.py:1` |  | What one run has spent, shared by the runner (the bot's calls at list price) and the judge (Jev's real spend). |
| evidence.py | `eval/evidence.py:1` |  | What retrieval gave a turn, read back from its stored spans. Pure functions over span documents (dicts); no database here. |
| knowledge.py | `eval/knowledge.py:1` |  | The bank's documents come from the knowledge database, read-only; everything else lives in the eval database. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| knowledge.py | config.py | import | `eval/knowledge.py:9` | found (import) |
| knowledge.py | runner.py | import | `eval/knowledge.py:10` | found (import) |
| live.py | config.py | import | `eval/live.py:16` | found (import) |
| live.py | evidence.py | import | `eval/live.py:14` | found (import) |
| live.py | knowledge.py | import | `eval/live.py:31` | found (import) |
| live.py | runner.py | import | `eval/live.py:17` | found (import) |
| run.py | config.py | import | `eval/run.py:11` | found (import) |
| run.py | knowledge.py | import | `eval/run.py:12` | found (import) |
| run.py | live.py | import | `eval/run.py:47` | found (import) |
| run.py | runner.py | import | `eval/run.py:10` | found (import) |
| run.py | spend.py | import | `eval/run.py:67` | found (import) |
| runner.py | config.py | import | `eval/runner.py:20` | found (import) |
| runner.py | spend.py | import | `eval/runner.py:22` | found (import) |

## Imports outside this part

| Module | Imports (calls found) | Imported by (calls found) |
|---|---|---|
| `eval/run.py` | `app/config.py` (3), `app/db.py` (1), `app/log.py`, `app/obs.py` (2), `eval/calibration.py` (3), `eval/judge.py` (3), `eval/metrics.py` (1), `scripts/eval_validate_cases.py` (1) | none |
| `eval/runner.py` | `app/db.py`, `eval/checks.py` (5), `eval/judge.py`, `eval/judging.py` (2), `eval/metrics.py` | `eval/runner.py` (4), `eval/runner.py` (1) |
| `eval/live.py` | `app/chat.py` (1), `app/config.py` (4), `app/db.py` (7), `app/ingest/models.py` (1), `app/log.py` (2), `app/main.py` (1), `app/money.py` (1), `app/obs.py`, `app/uploads.py` (3), `app/usage.py` (1), `eval/checks.py` (3), `scripts/seed_db.py` (1) | `eval/live.py` (1), `eval/live.py` (1), `eval/live.py` (1), `eval/live.py` (1) |
| `eval/config.py` | none | `eval/config.py` (1), `eval/config.py` (1), `eval/config.py` (1), `eval/config.py` (1), `eval/config.py`, `eval/config.py` (1), `eval/config.py` (1), `eval/config.py` (2) |
| `eval/spend.py` | none | `eval/spend.py` |
| `eval/evidence.py` | none | none |
| `eval/knowledge.py` | `app/ingest/store.py`, `app/log.py` (5) | none |
