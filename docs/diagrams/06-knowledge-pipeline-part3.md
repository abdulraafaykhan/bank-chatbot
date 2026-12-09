# D6. Knowledge pipeline (step 13): from the question to a checked answer

Retrieval runs in code with absolute relevance gates. The model sees the passages and writes one short answer; code then checks every number and citation, repairs or quotes the source, and strips internal wording. Part 3 of 5: Answer. A dashed box leads to another part; the Table tab lists each hand-off.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart TB
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  subgraph g0["Answer"]
    direction TB
    nomatch("answers.not_found<br/>config/messages.yaml:52")
    fit["Registry.fit<br/>app/tools/registry.py:248"]
    answer["Runner.answer<br/>app/agent.py:468"]
    prompt{{"knowledge_answer prompt<br/>prompts/knowledge_answer.txt:1"}}
    model{{"Runner._ask<br/>app/agent.py:407"}}
  end
  from_p2(["comes from part 2: Search<br/>config/settings.yaml:128"])
  from_p1(["comes from part 1: Search<br/>app/tools/registry.py:129"])
  to_p4(["continues in part 4: Verify<br/>app/agent.py:532"])
  from_p2 -->|"both gates fail"| nomatch
  from_p1 -->|"fit"| fit
  from_p1 -->|"passages found"| answer
  prompt -->|"template"| answer
  answer -->|"_ask"| model
  answer -->|"_conclude"| to_p4
  class fit,answer code
  class nomatch config
  class prompt,model model
  class from_p2,from_p1,to_p4 stub
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| answers.not_found | `config/messages.yaml:52` | `answers.not_found` | Below both gates: code declines with the handoff button; the model is not asked. |
| Registry.fit | `app/tools/registry.py:248` | `config/settings.yaml:122` retrieval.max_passages_per_turn<br>`config/settings.yaml:124` retrieval.min_passage_tokens | Dedupes and trims passages to the turn budget. |
| Runner.answer | `app/agent.py:468` | `config/settings.yaml:177` llm.max_output_tokens | ONE model call, no tools. |
| knowledge_answer prompt | `prompts/knowledge_answer.txt:1` |  | You answer for {{bank_name}} using ONLY the numbered passages below. |
| Runner._ask | `app/agent.py:407` | `config/settings.yaml:17` models.agent | Walks the model chain (see D9). |
| comes from part 2: Search | `config/settings.yaml:128` | `retrieval.min_score` | These arrows come from part 2. |
| comes from part 1: Search | `app/tools/registry.py:129` |  | These arrows come from part 1. |
| continues in part 4: Verify | `app/agent.py:532` |  | These arrows continue in part 4. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| comes from part 2: Search | answers.not_found | flow |  | not a call (order or data flow) |
| comes from part 1: Search | Registry.fit | call | `app/tools/registry.py:174` | found (inferred) |
| comes from part 1: Search | Runner.answer | flow |  | not a call (order or data flow) |
| knowledge_answer prompt | Runner.answer | flow |  | not a call (order or data flow) |
| Runner.answer | Runner._ask | call | `app/agent.py:481` | found (exact) |
| Runner.answer | continues in part 4: Verify | call | `app/agent.py:485` | found (exact) |

## Hand-offs between parts

| From | Arrow | To | Where |
|---|---|---|---|
| retrieval.min_score (part 2) | both gates fail | answers.not_found | this part |
| BoundTool._dispatch (part 1) | fit | Registry.fit | this part |
| Chat._step_knowledge (part 1) | passages found | Runner.answer | this part |
| Runner.answer | _conclude | Runner._conclude | part 4 |
