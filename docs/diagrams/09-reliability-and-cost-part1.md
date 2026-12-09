# D9. Reliability and cost: breaker, model chain, limits, budgets, retries

Failed attempts (429, 400, 413, timeouts) are attempts, never reasoning steps or tool calls. A model that answered 429 is skipped until its cooldown ends; each limit is a config key and each stop leaves a reason code. Part 1 of 4: Model chain and retries. A box that appears in several parts is the same function.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart LR
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  ask["Runner._ask<br/>app/agent.py:407"]
  chain["Runner._chain<br/>app/agent.py:370"]
  native{{"Runner._native<br/>app/agent.py:256"}}
  send{{"LoggedTransport.send<br/>app/agent.py:133"}}
  failed["ModelHealth.failed<br/>app/breaker.py:88"]
  r_model_fallback("turn_reasons.model_fallback<br/>config/reasons.yaml:24")
  r_request_too_large("turn_reasons.request_too_large<br/>config/reasons.yaml:28")
  r_malformed_tool_call("turn_reasons.malformed_tool_call<br/>config/reasons.yaml:27")
  r_attempts_exhausted("turn_reasons.attempts_exhausted<br/>config/reasons.yaml:29")
  r_model_failed("turn_reasons.model_failed<br/>config/reasons.yaml:30")
  retry("answers.retry_later<br/>config/messages.yaml:73")
  ask -->|"_chain"| chain
  ask -->|"_attempt"| native
  native -->|"HTTP request"| send
  ask -->|"429, 400, 413 or timeout"| failed
  ask -.->|"413: one retry with less<br/>context"| r_request_too_large
  ask -.->|"400: one retry that<br/>shows the error"| r_malformed_tool_call
  ask -.->|"next model in the chain"| r_model_fallback
  ask -.->|"attempts used up"| r_attempts_exhausted
  ask -.->|"no model answered"| r_model_failed
  r_model_failed -.->|"customer wording"| retry
  class ask,chain,failed code
  class r_model_fallback,r_request_too_large,r_malformed_tool_call,r_attempts_exhausted,r_model_failed,retry config
  class native,send model
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| Runner._ask | `app/agent.py:407` | `config/settings.yaml:57` agent.max_attempts_per_turn<br>`config/settings.yaml:54` agent.max_steps | Walks the model chain; counts attempts and steps separately. |
| Runner._chain | `app/agent.py:370` | `config/settings.yaml:17` models.agent<br>`config/settings.yaml:18` models.agent_fallbacks | gpt-oss-20b first, then the fallbacks in order. |
| Runner._native | `app/agent.py:256` | `config/settings.yaml:177` llm.max_output_tokens<br>`config/settings.yaml:163` llm.timeout_seconds | One provider request (Groq or Gemini) with a per-role output cap. |
| LoggedTransport.send | `app/agent.py:133` |  | A framework retry on a cooling model gets a synthetic 429 with no request sent. |
| ModelHealth.failed | `app/breaker.py:88` | `config/settings.yaml:172` llm.bad_request_threshold<br>`config/settings.yaml:171` llm.cooldown_seconds<br>`config/settings.yaml:173` llm.bad_request_cooldown_seconds | A 429 cools the model; repeated 400 or 413 cool it longer. |
| turn_reasons.model_fallback | `config/reasons.yaml:24` | `turn_reasons.model_fallback` |  |
| turn_reasons.request_too_large | `config/reasons.yaml:28` | `turn_reasons.request_too_large` |  |
| turn_reasons.malformed_tool_call | `config/reasons.yaml:27` | `turn_reasons.malformed_tool_call` |  |
| turn_reasons.attempts_exhausted | `config/reasons.yaml:29` | `turn_reasons.attempts_exhausted` |  |
| turn_reasons.model_failed | `config/reasons.yaml:30` | `turn_reasons.model_failed` |  |
| answers.retry_later | `config/messages.yaml:73` | `answers.retry_later` | What the customer sees when every model failed. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| Runner._ask | Runner._chain | call | `app/agent.py:413` | found (exact) |
| Runner._ask | Runner._native | call | `app/agent.py:431` | found via Runner._attempt |
| Runner._native | LoggedTransport.send | flow |  | not a call (order or data flow) |
| Runner._ask | ModelHealth.failed | call | `app/agent.py:455` | found (inferred) |
| Runner._ask | turn_reasons.request_too_large | cfg |  | declared |
| Runner._ask | turn_reasons.malformed_tool_call | cfg |  | declared |
| Runner._ask | turn_reasons.model_fallback | cfg |  | declared |
| Runner._ask | turn_reasons.attempts_exhausted | cfg |  | declared |
| Runner._ask | turn_reasons.model_failed | cfg |  | declared |
| turn_reasons.model_failed | answers.retry_later | cfg |  | declared |

