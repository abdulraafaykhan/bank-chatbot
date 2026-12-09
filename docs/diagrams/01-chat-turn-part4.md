# D1. One chat turn end to end

A customer message from the browser to the stored trace, in seven parts that read in order. Each box is a function with its file and line; the numbered arrows run in order, and a note at the top and bottom of a part names the arrow that joins it to its neighbours. Steps 1 to 11 and 13 answer in code (or with one model call that has no tools); step 12 is the only tool loop. Part 4 of 7: Knowledge path (step 13).

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
sequenceDiagram
  autonumber
  box rgb(209,250,229)
    participant know as Step 13 knowledge<br/>app/chat.py:567
    participant tool as BoundTool._dispatch (tools)<br/>app/tools/registry.py:129
    participant rag as search_knowledge<br/>app/rag.py:70
    participant run as Runner.run, Runner.answer<br/>app/agent.py:488
  end
  box rgb(255,237,213)
    participant native as Model call (Groq or Gemini)<br/>app/agent.py:256
  end
  Note over know: from part 3: step 13<br/>Chat._step_knowledge app/chat.py:567
  know->>tool: search_bank_knowledge
  tool->>rag: search_knowledge
  rag-->>know: passages, or no good match
  know->>run: Runner.answer: one call, no tools
  run->>native: model request, no tools
  Note over run: continues in part 6:<br/>Runner._conclude
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| Step 13 knowledge | `app/chat.py:567` | `config/router.yaml:8` knowledge_path | Retrieval in code, then one model call with no tools. |
| BoundTool._dispatch (tools) | `app/tools/registry.py:129` | `config/observability.yaml:27` account_tools | Visibility, login check at run time, limits, audit, result. |
| search_knowledge | `app/rag.py:70` | `config/settings.yaml:128` retrieval.min_score | Hybrid search with the relevance gate. |
| Runner.run, Runner.answer | `app/agent.py:488` | `config/settings.yaml:54` agent.max_steps | Walks the model chain; answer() is the one-call variant. |
| Model call (Groq or Gemini) | `app/agent.py:256` | `config/settings.yaml:17` models.agent | LoggedTransport.send is the HTTP call; the order is models.agent then agent_fallbacks. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| Step 13 knowledge | BoundTool._dispatch (tools) | flow |  | not a call (order or data flow) |
| BoundTool._dispatch (tools) | search_knowledge | flow |  | not a call (order or data flow) |
| search_knowledge | Step 13 knowledge | return |  | not a call (order or data flow) |
| Step 13 knowledge | Runner.run, Runner.answer | call | `app/chat.py:571` | found via Chat._agent |
| Runner.run, Runner.answer | Model call (Groq or Gemini) | call | `app/agent.py:496` | found via Runner._conclude > Runner._repair |

