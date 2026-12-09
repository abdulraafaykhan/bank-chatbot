# D11. Eval layer: cases, runner, pipeline, checks, judge, metrics, database, API, page

An eval run drives the real app in process on a separate database whose name ends in _eval; code checks mark most answers and the Jev judge marks three questions code cannot. Runs start from the command line only; the page and API read. Part 1 of 4: Cases, validation and the run. A box that appears in several parts is the same function.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart TB
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  cases[("chat_cases.yaml<br/>eval/cases/chat_cases.yaml:1")]
  validate["validate<br/>scripts/eval_validate_cases.py:119"]
  main["main<br/>eval/run.py:100"]
  execute["execute<br/>eval/run.py:61"]
  runall["Runner.run<br/>eval/runner.py:210"]
  runner["Runner.run_case<br/>eval/runner.py:184"]
  guard["assert_eval_db<br/>eval/runner.py:36"]
  use["use_eval_db<br/>eval/live.py:27"]
  noindex["forbid_search_index_changes<br/>eval/knowledge.py:19"]
  know["KnowledgeStore<br/>eval/knowledge.py:67"]
  cases -->|"read and checked"| validate
  validate -->|"errors stop the run"| main
  main -->|"execute"| execute
  main -->|"assert_eval_db"| guard
  execute -->|"use_eval_db"| use
  use -->|"forbid_search_index_changes"| noindex
  execute -->|"knowledge_store"| know
  execute -->|"Runner.run"| runall
  runall -->|"run_case for each case"| runner
  class validate,main,execute,runall,runner,guard,use,noindex,know code
  class cases data
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| chat_cases.yaml | `eval/cases/chat_cases.yaml:1` |  | The exam: cases with who asks, what is said and what must hold. |
| validate | `scripts/eval_validate_cases.py:119` |  | Refuses to start on a mistyped field, unknown outcome or reason code, or a missing file. |
| main | `eval/run.py:100` |  | CLI: --smoke, --all, --group, --case, --limit, --dry-run, --no-judge. |
| execute | `eval/run.py:61` | `config/eval.yaml:9` budget_usd | Opens the eval database, builds the pipeline and the judge, runs, stores. |
| Runner.run | `eval/runner.py:210` |  | Runs the selected cases (a pool of cfg.concurrency workers) and stops starting new ones at the budget. |
| Runner.run_case | `eval/runner.py:184` | `config/eval.yaml:7` repeats<br>`config/eval.yaml:12` critical_field | A critical case runs repeats times; it passes only if every repeat passes. |
| assert_eval_db | `eval/runner.py:36` | `config/eval.yaml:2` db_name | The database name must end with _eval and differ from the demo database. |
| use_eval_db | `eval/live.py:27` |  | Points every app database call of the process at the eval database. |
| forbid_search_index_changes | `eval/knowledge.py:19` |  | Search-index create, update and drop calls are refused in every database. |
| KnowledgeStore | `eval/knowledge.py:67` | `config/eval.yaml:5` knowledge_db<br>`config/eval.yaml:6` knowledge_collections | The bank documents are read from the demo database, read-only. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| chat_cases.yaml | validate | flow |  | not a call (order or data flow) |
| validate | main | flow |  | not a call (order or data flow) |
| main | execute | call | `eval/run.py:120` | found (exact) |
| main | assert_eval_db | call | `eval/run.py:104` | found (exact) |
| execute | use_eval_db | call | `eval/run.py:69` | found (exact) |
| use_eval_db | forbid_search_index_changes | call | `eval/live.py:34` | found (exact) |
| execute | KnowledgeStore | flow |  | not a call (order or data flow) |
| execute | Runner.run | flow |  | not a call (order or data flow) |
| Runner.run | Runner.run_case | call | `eval/runner.py:212` | found via Runner._one |

