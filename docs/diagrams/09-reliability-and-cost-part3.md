# D9. Reliability and cost: breaker, model chain, limits, budgets, retries

Failed attempts (429, 400, 413, timeouts) are attempts, never reasoning steps or tool calls. A model that answered 429 is skipped until its cooldown ends; each limit is a config key and each stop leaves a reason code. Part 3 of 4: Token budgets. A box that appears in several parts is the same function.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart LR
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  ask["Runner._ask<br/>app/agent.py:407"]
  native{{"Runner._native<br/>app/agent.py:256"}}
  transport["LoggedTransport.handle_request<br/>app/agent.py:146"]
  promptsize["note_prompt_size<br/>app/agent.py:45"]
  turnbudget["TurnBudget.check<br/>app/agent.py:64"]
  r_token_budget("turn_reasons.token_budget<br/>config/reasons.yaml:22")
  messages["Runner._messages<br/>app/agent.py:391"]
  carried["Runner._carried<br/>app/agent.py:380"]
  conclude["Runner._conclude<br/>app/agent.py:532"]
  r_limit_reached("turn_reasons.limit_reached<br/>config/reasons.yaml:21")
  ask -->|"_attempt"| native
  messages -->|"results already<br/>obtained, trimmed after<br/>a 413"| carried
  ask -->|"build(note, trimmed)<br/>callback"| messages
  native -->|"httpx transport"| transport
  transport -->|"note_prompt_size"| promptsize
  ask -->|"the reply (or None) is<br/>concluded by the caller"| conclude
  native -->|"check before each step"| turnbudget
  turnbudget -.->|"over budget"| r_token_budget
  ask -.->|"steps used up"| r_limit_reached
  class ask,transport,promptsize,turnbudget,messages,carried,conclude code
  class r_token_budget,r_limit_reached config
  class native model
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| Runner._ask | `app/agent.py:407` | `config/settings.yaml:57` agent.max_attempts_per_turn<br>`config/settings.yaml:54` agent.max_steps | Walks the model chain; counts attempts and steps separately. |
| Runner._native | `app/agent.py:256` | `config/settings.yaml:177` llm.max_output_tokens<br>`config/settings.yaml:163` llm.timeout_seconds | One provider request (Groq or Gemini) with a per-role output cap. |
| LoggedTransport.handle_request | `app/agent.py:146` |  | Every Groq request passes here: masking scan, prompt size note, token metering. |
| note_prompt_size | `app/agent.py:45` | `config/settings.yaml:59` agent.prompt_token_budget | Warns when one prompt is over budget. |
| TurnBudget.check | `app/agent.py:64` | `config/settings.yaml:62` agent.turn_input_token_budget | Stops the turn before a step that would pass the per-turn input budget. |
| turn_reasons.token_budget | `config/reasons.yaml:22` | `turn_reasons.token_budget` |  |
| Runner._messages | `app/agent.py:391` | `config/settings.yaml:50` session.history_turns<br>`config/conversation.yaml:150` agent.history_token_budget | History is user and final assistant words only, within a token budget. |
| Runner._carried | `app/agent.py:380` | `config/settings.yaml:123` retrieval.turn_context_tokens | Tool results a failed model already obtained; trimmed after a 413. |
| Runner._conclude | `app/agent.py:532` |  | After the model answered: limits, no-match decline, number and citation check, repair, guard. |
| turn_reasons.limit_reached | `config/reasons.yaml:21` | `turn_reasons.limit_reached` |  |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| Runner._ask | Runner._native | call | `app/agent.py:431` | found via Runner._attempt |
| Runner._messages | Runner._carried | call | `app/agent.py:403` | found (exact) |
| Runner._ask | Runner._messages | flow |  | not a call (order or data flow) |
| Runner._native | LoggedTransport.handle_request | flow |  | not a call (order or data flow) |
| LoggedTransport.handle_request | note_prompt_size | call | `app/agent.py:151` | found (exact) |
| Runner._ask | Runner._conclude | flow |  | not a call (order or data flow) |
| Runner._native | TurnBudget.check | flow |  | not a call (order or data flow) |
| TurnBudget.check | turn_reasons.token_budget | cfg |  | declared |
| Runner._ask | turn_reasons.limit_reached | cfg |  | declared |

