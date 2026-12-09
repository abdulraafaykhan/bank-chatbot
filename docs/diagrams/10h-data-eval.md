# D10h. Data: evaluation runs, results, judgments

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
    col_eval_runs[("eval_runs<br/>eval/live.py:51")]
    col_eval_case_results[("eval_case_results<br/>eval/live.py:52")]
    col_eval_judgments[("eval_judgments<br/>eval/live.py:53")]
  end
  subgraph g1["Functions"]
    direction LR
    fn_app_eval_queries_py__cases["cases<br/>app/eval_queries.py:150"]
    fn_app_eval_queries_py__diff["diff<br/>app/eval_queries.py:165"]
    fn_app_eval_queries_py__judge["judge<br/>app/eval_queries.py:183"]
    fn_app_eval_queries_py__results_of["results_of<br/>app/eval_queries.py:108"]
    fn_eval_diff_py__load_run["load_run<br/>eval/diff.py:52"]
    fn_eval_live_py__reset_eval_db["reset_eval_db<br/>eval/live.py:40"]
    fn_eval_judge_py__MongoJudgments___init__["MongoJudgments.__init__<br/>eval/judge.py:81"]
  end
  fn_app_eval_queries_py__cases -.->|"r"| col_eval_runs
  fn_app_eval_queries_py__diff -.->|"r"| col_eval_runs
  fn_app_eval_queries_py__judge -.->|"r"| col_eval_runs
  fn_app_eval_queries_py__results_of -.->|"r"| col_eval_case_results
  fn_eval_diff_py__load_run -.->|"r"| col_eval_case_results
  fn_eval_live_py__reset_eval_db -.->|"w"| col_eval_case_results
  fn_eval_judge_py__MongoJudgments___init__ -.->|"uses"| col_eval_judgments
  fn_eval_live_py__reset_eval_db -.->|"w"| col_eval_judgments
  class fn_app_eval_queries_py__cases,fn_app_eval_queries_py__diff,fn_app_eval_queries_py__judge,fn_app_eval_queries_py__results_of,fn_eval_diff_py__load_run,fn_eval_live_py__reset_eval_db,fn_eval_judge_py__MongoJudgments___init__ code
  class col_eval_runs,col_eval_case_results,col_eval_judgments data
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| eval_runs | `eval/live.py:51` |  | MongoDB collection |
| eval_case_results | `eval/live.py:52` |  | MongoDB collection |
| eval_judgments | `eval/live.py:53` |  | MongoDB collection |
| cases | `app/eval_queries.py:150` |  | {items: [case_row], failing: n, review: n}. only=failing keeps the cases that did not pass; only=review the ones with an undecided judge check. |
| diff | `app/eval_queries.py:165` |  | Cases newly failing and newly passing from run a to run b (with b's trace for each), cases only in one run, and the overall metrics that moved. |
| judge | `app/eval_queries.py:183` |  | The judge panel: Jev vs code agreement overall and per pair, how many judgments are for review or not judged (and why), calls and spend against the budget, and kappa when a person has labelled the sheet. |
| results_of | `app/eval_queries.py:108` |  |  |
| load_run | `eval/diff.py:52` |  |  |
| reset_eval_db | `eval/live.py:40` |  | Clear chat state, reseed the customers from seed/*.json and make sure the ordinary indexes exist (never a search index). |
| MongoJudgments.__init__ | `eval/judge.py:81` |  |  |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| cases | eval_runs | data | `app/eval_queries.py:152` | found (read) |
| diff | eval_runs | data | `app/eval_queries.py:168` | found (read) |
| judge | eval_runs | data | `app/eval_queries.py:185` | found (read) |
| results_of | eval_case_results | data | `app/eval_queries.py:109` | found (read) |
| load_run | eval_case_results | data | `eval/diff.py:57` | found (read) |
| reset_eval_db | eval_case_results | data | `eval/live.py:52` | found (write) |
| MongoJudgments.__init__ | eval_judgments | data | `eval/judge.py:83` | found (ref) |
| reset_eval_db | eval_judgments | data | `eval/live.py:53` | found (write) |

## All readers and writers

| Collection | Mode | Function | File:line |
|---|---|---|---|
| eval_runs | r | `runs` | `app/eval_queries.py:84` |
| eval_runs | r | `run_detail` | `app/eval_queries.py:134` |
| eval_runs | r | `run_detail` | `app/eval_queries.py:132` |
| eval_runs | r | `run_detail` | `app/eval_queries.py:129` |
| eval_runs | r | `cases` | `app/eval_queries.py:152` |
| eval_runs | r | `diff` | `app/eval_queries.py:168` |
| eval_runs | r | `judge` | `app/eval_queries.py:185` |
| eval_runs | r | `load_run` | `eval/diff.py:54` |
| eval_runs | w | `reset_eval_db` | `eval/live.py:51` |
| eval_runs | ref | `MongoSource.latest_run_id` | `eval/report.py:183` |
| eval_runs | ref | `MongoSource.run` | `eval/report.py:187` |
| eval_runs | ref | `MongoResults.start_run` | `eval/runner.py:120` |
| eval_runs | ref | `MongoResults.finish_run` | `eval/runner.py:126` |
| eval_case_results | r | `results_of` | `app/eval_queries.py:109` |
| eval_case_results | r | `load_run` | `eval/diff.py:57` |
| eval_case_results | w | `reset_eval_db` | `eval/live.py:52` |
| eval_case_results | ref | `MongoSource.results` | `eval/report.py:190` |
| eval_case_results | ref | `MongoResults.save_result` | `eval/runner.py:123` |
| eval_judgments | w | `reset_eval_db` | `eval/live.py:53` |
| eval_judgments | ref | `MongoJudgments.__init__` | `eval/judge.py:83` |
