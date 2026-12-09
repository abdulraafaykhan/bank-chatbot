# D11. Eval layer: cases, runner, pipeline, checks, judge, metrics, database, API, page

An eval run drives the real app in process on a separate database whose name ends in _eval; code checks mark most answers and the Jev judge marks three questions code cannot. Runs start from the command line only; the page and API read. Part 2 of 4: Driving the pipeline and marking. A box that appears in several parts is the same function.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart TB
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  runner["Runner.run_case<br/>eval/runner.py:184"]
  live["LivePipeline.run_attempt<br/>eval/live.py:237"]
  send["LivePipeline._send<br/>eval/live.py:206"]
  app["create_app<br/>app/main.py:124"]
  evidence["passages<br/>eval/evidence.py:26"]
  checks["run_checks<br/>eval/checks.py:283"]
  judging["judge_attempt<br/>eval/judging.py:36"]
  jev{{"JevJudge.judge<br/>eval/judge.py:145"}}
  cache[("eval_judgments<br/>eval/live.py:53")]
  spend["Spend.exhausted<br/>eval/spend.py:23"]
  runner -->|"run_attempt"| live
  live -->|"_run_session, then _send"| send
  send -->|"TestClient"| app
  live -->|"trace evidence"| evidence
  runner -->|"run_checks"| checks
  runner -->|"judge_attempt"| judging
  judging -->|"JevJudge.judge"| jev
  jev -->|"cache by input"| cache
  jev -->|"budget check before each<br/>call"| spend
  class runner,live,send,app,evidence,checks,judging,spend code
  class jev model
  class cache data
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| Runner.run_case | `eval/runner.py:184` | `config/eval.yaml:7` repeats<br>`config/eval.yaml:12` critical_field | A critical case runs repeats times; it passes only if every repeat passes. |
| LivePipeline.run_attempt | `eval/live.py:237` | `config/eval.yaml:13` login_otp<br>`config/eval.yaml:15` upload_wait_seconds | Logs in with the demo OTP, uploads files, waits until Ready, sends each message. |
| LivePipeline._send | `eval/live.py:206` |  | POST /api/chat through an in-process TestClient. |
| create_app | `app/main.py:124` |  | The same application as production. |
| passages | `eval/evidence.py:26` | `config/eval.yaml:14` trace_wait_seconds | Reads the stored trace of the turn for the checks and the judge. |
| run_checks | `eval/checks.py:283` |  | 16 code checks on the last turn; any failed check fails the case. |
| judge_attempt | `eval/judging.py:36` | `config/eval.yaml:23` jev.low_confidence | Relevance, sufficiency and groundedness; a doubtful judgment is flagged for review. |
| JevJudge.judge | `eval/judge.py:145` | `config/eval.yaml:21` jev.model<br>`config/eval.yaml:24` jev.judge_version | Jev answers one multiple-choice question per call. |
| eval_judgments | `eval/live.py:53` |  | Judgments are cached across runs. |
| Spend.exhausted | `eval/spend.py:23` | `config/eval.yaml:9` budget_usd<br>`config/eval.yaml:25` jev.price_per_mtok_input_usd | At the limit no new case starts. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| Runner.run_case | LivePipeline.run_attempt | flow |  | not a call (order or data flow) |
| LivePipeline.run_attempt | LivePipeline._send | flow |  | not a call (order or data flow) |
| LivePipeline._send | create_app | flow |  | not a call (order or data flow) |
| LivePipeline.run_attempt | passages | flow |  | not a call (order or data flow) |
| Runner.run_case | run_checks | flow |  | not a call (order or data flow) |
| Runner.run_case | judge_attempt | flow |  | not a call (order or data flow) |
| judge_attempt | JevJudge.judge | call | `eval/judging.py:72` | found (inferred) |
| JevJudge.judge | eval_judgments | flow |  | not a call (order or data flow) |
| JevJudge.judge | Spend.exhausted | flow |  | not a call (order or data flow) |

