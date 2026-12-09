# D1. One chat turn end to end

A customer message from the browser to the stored trace, in seven parts that read in order. Each box is a function with its file and line; the numbered arrows run in order, and a note at the top and bottom of a part names the arrow that joins it to its neighbours. Steps 1 to 11 and 13 answer in code (or with one model call that has no tools); step 12 is the only tool loop. Part 5 of 7: Agent path, tools and model chain (step 12).

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
sequenceDiagram
  autonumber
  box rgb(209,250,229)
    participant agent as Step 12 agent (Chat._agent)<br/>app/chat.py:30
    participant run as Runner.run, Runner.answer<br/>app/agent.py:488
    participant breaker as ModelHealth (breaker)<br/>app/breaker.py:63
  end
  box rgb(255,237,213)
    participant native as Model call (Groq or Gemini)<br/>app/agent.py:256
  end
  box rgb(209,250,229)
    participant tool as BoundTool._dispatch (tools)<br/>app/tools/registry.py:129
  end
  Note over agent: from part 3: step 12<br/>Chat._step_agent app/chat.py:559
  agent->>run: Runner.run
  run->>breaker: headroom and cooldown check
  loop each model in the chain until one answers
  run->>native: request, a 429, 400, 413 or timeout<br/>moves on
  native->>tool: tool calls the model proposes
  tool-->>native: tool results
  end
  Note over run: continues in part 6:<br/>Runner._conclude
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| Step 12 agent (Chat._agent) | `app/chat.py:30` |  | Builds the tool registry, runs the agent, adds code-built lines. |
| Runner.run, Runner.answer | `app/agent.py:488` | `config/settings.yaml:54` agent.max_steps | Walks the model chain; answer() is the one-call variant. |
| ModelHealth (breaker) | `app/breaker.py:63` | `config/settings.yaml:178` llm.model_limits<br>`config/settings.yaml:171` llm.cooldown_seconds | Skips a cooling model or one without headroom. |
| Model call (Groq or Gemini) | `app/agent.py:256` | `config/settings.yaml:17` models.agent | LoggedTransport.send is the HTTP call; the order is models.agent then agent_fallbacks. |
| BoundTool._dispatch (tools) | `app/tools/registry.py:129` | `config/observability.yaml:27` account_tools | Visibility, login check at run time, limits, audit, result. |
| Chat._step_agent (referenced) | `app/chat.py:559` | | Rates, EMI, statements, service requests and escalation need tools; they keep the agent loop. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| Step 12 agent (Chat._agent) | Runner.run, Runner.answer | call | `app/chat.py:33` | found (inferred) |
| Runner.run, Runner.answer | ModelHealth (breaker) | call | `app/agent.py:495` | found via Runner._ask |
| Runner.run, Runner.answer | Model call (Groq or Gemini) | call | `app/agent.py:496` | found via Runner._conclude > Runner._repair |
| Model call (Groq or Gemini) | BoundTool._dispatch (tools) | flow |  | not a call (order or data flow) |
| BoundTool._dispatch (tools) | Model call (Groq or Gemini) | return |  | not a call (order or data flow) |

