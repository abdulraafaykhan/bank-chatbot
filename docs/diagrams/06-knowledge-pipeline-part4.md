# D6. Knowledge pipeline (step 13): from the question to a checked answer

Retrieval runs in code with absolute relevance gates. The model sees the passages and writes one short answer; code then checks every number and citation, repairs or quotes the source, and strips internal wording. Part 4 of 5: Verify. A dashed box leads to another part; the Table tab lists each hand-off.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart TB
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  subgraph g0["Verify"]
    direction TB
    conclude["Runner._conclude<br/>app/agent.py:532"]
    check["check<br/>app/verify.py:58"]
    repair["Runner._repair<br/>app/agent.py:334"]
    p_repair{{"repair prompt<br/>prompts/repair.txt:1"}}
    show["Runner._show_sources<br/>app/agent.py:498"]
    terms["term_share<br/>app/names.py:54"]
    unverified("answers.unverified_number<br/>config/messages.yaml:54")
    guard["Runner._guard<br/>app/agent.py:363"]
    reply["Chat._settle<br/>app/chat.py:68"]
  end
  from_p3(["comes from part 3: Answer<br/>app/agent.py:468"])
  from_p1(["comes from part 1: Search<br/>app/chat.py:567"])
  from_p3 -->|"_conclude"| conclude
  conclude -->|"check"| check
  conclude -->|"_repair on failure"| repair
  p_repair -->|"template"| repair
  conclude -->|"_show_sources if repair<br/>fails"| show
  show -->|"term_share"| terms
  show -.->|"no related passage:<br/>decline"| unverified
  conclude -->|"_guard"| guard
  from_p1 -->|"_settle"| reply
  class conclude,check,repair,show,terms,guard,reply code
  class unverified config
  class p_repair model
  class from_p3,from_p1 stub
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| Runner._conclude | `app/agent.py:532` |  | Everything after the model answered. |
| check | `app/verify.py:58` | `config/settings.yaml:185` verify.tolerance_abs<br>`config/settings.yaml:186` verify.year_range | Every number in the reply must exist in the tool output; every [n] must exist. |
| Runner._repair | `app/agent.py:334` |  | Rewrites the one failing sentence from the passages it cites. |
| repair prompt | `prompts/repair.txt:1` |  | One sentence of your answer failed a check: {{bad_numbers}}. |
| Runner._show_sources | `app/agent.py:498` | `config/settings.yaml:187` verify.show_sources_max<br>`config/settings.yaml:191` verify.show_sources_min_term_share | Repair failed: quote the cited passages, only those that hold the question's words. |
| term_share | `app/names.py:54` |  | Topic check for the fallback quote. |
| answers.unverified_number | `config/messages.yaml:54` | `answers.unverified_number` | value `I couldn't confirm that figure against our documents, so I won't guess` |
| Runner._guard | `app/agent.py:363` | `config/messages.yaml:45` guard.internal_phrases | Removes any sentence with tool or error wording. |
| Chat._settle | `app/chat.py:68` |  | Outcome answered or declined; citations returned only for passages the reply cites. |
| comes from part 3: Answer | `app/agent.py:468` |  | These arrows come from part 3. |
| comes from part 1: Search | `app/chat.py:567` |  | These arrows come from part 1. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| comes from part 3: Answer | Runner._conclude | call | `app/agent.py:485` | found (exact) |
| Runner._conclude | check | call | `app/agent.py:568` | found (exact) |
| Runner._conclude | Runner._repair | call | `app/agent.py:581` | found (exact) |
| repair prompt | Runner._repair | flow |  | not a call (order or data flow) |
| Runner._conclude | Runner._show_sources | call | `app/agent.py:584` | found (exact) |
| Runner._show_sources | term_share | call | `app/agent.py:513` | found (exact) |
| Runner._show_sources | answers.unverified_number | cfg |  | declared |
| Runner._conclude | Runner._guard | call | `app/agent.py:587` | found (exact) |
| comes from part 1: Search | Chat._settle | call | `app/chat.py:581` | found (exact) |

## Hand-offs between parts

| From | Arrow | To | Where |
|---|---|---|---|
| Runner.answer (part 3) | _conclude | Runner._conclude | this part |
| Chat._step_knowledge (part 1) | _settle | Chat._settle | this part |
