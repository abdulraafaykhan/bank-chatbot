# D9. Reliability and cost: breaker, model chain, limits, budgets, retries

Failed attempts (429, 400, 413, timeouts) are attempts, never reasoning steps or tool calls. A model that answered 429 is skipped until its cooldown ends; each limit is a config key and each stop leaves a reason code. Part 2 of 4: Breaker, headroom and quota. A box that appears in several parts is the same function.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart LR
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  ask["Runner._ask<br/>app/agent.py:407"]
  refusal["ModelHealth.refusal<br/>app/breaker.py:63"]
  reserve["ModelHealth.reserve<br/>app/breaker.py:79"]
  failed["ModelHealth.failed<br/>app/breaker.py:88"]
  ok["ModelHealth.succeeded<br/>app/breaker.py:84"]
  status["failure_status<br/>app/breaker.py:25"]
  quota["QuotaGuard.reserve<br/>app/llm.py:66"]
  send{{"LoggedTransport.send<br/>app/agent.py:133"}}
  r_circuit_open("turn_reasons.circuit_open<br/>config/reasons.yaml:25")
  r_no_headroom("turn_reasons.no_headroom<br/>config/reasons.yaml:26")
  lock["Sessions.lock<br/>app/session.py:147"]
  ask -->|"headroom check before<br/>every request"| refusal
  refusal -.->|"cooling"| r_circuit_open
  refusal -.->|"no requests or tokens<br/>left"| r_no_headroom
  ask -->|"reserve (inside _admit)"| reserve
  send -->|"reserve('llm')"| quota
  ask -->|"failure_status"| status
  ask -->|"429, 400, 413 or timeout"| failed
  ask -->|"success"| ok
  lock -->|"lease held for the turn"| ask
  class ask,refusal,reserve,failed,ok,status,quota,lock code
  class r_circuit_open,r_no_headroom config
  class send model
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| Runner._ask | `app/agent.py:407` | `config/settings.yaml:57` agent.max_attempts_per_turn<br>`config/settings.yaml:54` agent.max_steps | Walks the model chain; counts attempts and steps separately. |
| ModelHealth.refusal | `app/breaker.py:63` | `config/settings.yaml:178` llm.model_limits | Before sending: cooling or no requests or tokens left this minute. |
| ModelHealth.reserve | `app/breaker.py:79` |  | Reserves the request and its tokens in the rolling minute. |
| ModelHealth.failed | `app/breaker.py:88` | `config/settings.yaml:172` llm.bad_request_threshold<br>`config/settings.yaml:171` llm.cooldown_seconds<br>`config/settings.yaml:173` llm.bad_request_cooldown_seconds | A 429 cools the model; repeated 400 or 413 cool it longer. |
| ModelHealth.succeeded | `app/breaker.py:84` |  | Clears the failure run. |
| failure_status | `app/breaker.py:25` |  | HTTP status of a failure, found through wrapped exceptions. |
| QuotaGuard.reserve | `app/llm.py:66` | `config/settings.yaml:84` quotas.llm_requests_per_day | Daily provider quota (Pacific day). |
| LoggedTransport.send | `app/agent.py:133` |  | A framework retry on a cooling model gets a synthetic 429 with no request sent. |
| turn_reasons.circuit_open | `config/reasons.yaml:25` | `turn_reasons.circuit_open` |  |
| turn_reasons.no_headroom | `config/reasons.yaml:26` | `turn_reasons.no_headroom` |  |
| Sessions.lock | `app/session.py:147` | `config/settings.yaml:48` session.lease_seconds | One turn per session at a time; a second answers SESSION_BUSY (HTTP 409). |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| Runner._ask | ModelHealth.refusal | call | `app/agent.py:418` | found (inferred) |
| ModelHealth.refusal | turn_reasons.circuit_open | cfg |  | declared |
| ModelHealth.refusal | turn_reasons.no_headroom | cfg |  | declared |
| Runner._ask | ModelHealth.reserve | flow |  | not a call (order or data flow) |
| LoggedTransport.send | QuotaGuard.reserve | call | `app/agent.py:138` | found (inferred) |
| Runner._ask | failure_status | call | `app/agent.py:436` | found (exact) |
| Runner._ask | ModelHealth.failed | call | `app/agent.py:455` | found (inferred) |
| Runner._ask | ModelHealth.succeeded | call | `app/agent.py:457` | found (inferred) |
| Sessions.lock | Runner._ask | flow |  | not a call (order or data flow) |

