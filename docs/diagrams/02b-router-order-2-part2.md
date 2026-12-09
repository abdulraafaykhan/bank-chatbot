# D2. Router order, steps 8 to 13 of 13

The first step that returns a result wins; a step that returns nothing passes the message on. No model chooses the route (Chat._turn runs the order in config/router.yaml). Each step shows the config key that holds its phrases, one example phrase, the function that builds the reply and the message key the customer sees. This is the second half; steps 1 to 7 are in 02-router-order.md. Part 2 of 2: step 11: rate + step 12: agent + step 13: knowledge + after . A dashed box leads to another part; the Table tab lists each hand-off.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart LR
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  subgraph g0["step 11: rate"]
    direction LR
    s_rate["step 11: rate<br/>app/chat.py:532"]
    c_rate("rate.words = [rate, rates,<br/>interest]<br/>e.g. fd rate for 15 years<br/>config/router.yaml:65")
    h_rate["lookup_rate<br/>app/rag.py:425"]
    r_rate("messages.tenure_not_listed<br/>config/knowledge.yaml:128")
  end
  subgraph g1["step 12: agent"]
    direction LR
    s_agent["step 12: agent<br/>app/chat.py:559"]
    c_agent("agent.keywords<br/>e.g. emi for 5 lakh at 10% for 3<br/>years<br/>config/router.yaml:70")
    h_agent["Runner.run<br/>app/agent.py:488"]
    r_agent("safe.emi<br/>config/conversation.yaml:104")
  end
  subgraph g2["step 13: knowledge"]
    direction LR
    s_knowledge["step 13: knowledge<br/>app/chat.py:567"]
    c_knowledge("knowledge_path = rag_first<br/>e.g. what documents do i need to<br/>open a savings account<br/>config/router.yaml:8")
    h_knowledge["Runner.answer<br/>app/agent.py:468"]
    r_knowledge("answers.not_found<br/>config/messages.yaml:52")
  end
  subgraph g3["after the steps"]
    direction LR
    suffix["flow suffix and history<br/>app/chat.py:154"]
    settle["outcome and reason code<br/>app/chat.py:68"]
  end
  s_rate -.->|"matches"| c_rate
  c_rate -->|"handled by"| h_rate
  h_rate -->|"replies with"| r_rate
  s_agent -.->|"matches"| c_agent
  c_agent -->|"handled by"| h_agent
  h_agent -->|"replies with"| r_agent
  s_knowledge -.->|"matches"| c_knowledge
  c_knowledge -->|"handled by"| h_knowledge
  h_knowledge -->|"replies with"| r_knowledge
  suffix -->|"model replies only"| settle
  class s_rate,h_rate,s_agent,h_agent,s_knowledge,h_knowledge,suffix,settle code
  class c_rate,r_rate,c_agent,r_agent,c_knowledge,r_knowledge config
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| step 11: rate | `app/chat.py:532` |  | A rate question that names a product and a tenure or segment is checked in code: when the table has no such row, code says what is listed and offers a person. |
| rate.words (e.g. fd rate for 15 years) | `config/router.yaml:65` | `rate.words` | value `[rate, rates, interest]` |
| lookup_rate | `app/rag.py:425` |  |  |
| messages.tenure_not_listed | `config/knowledge.yaml:128` | `messages.tenure_not_listed` | value `{product} rates are listed for {tenures}, not for {asked}.` |
| step 12: agent | `app/chat.py:559` |  | Rates, EMI, statements, service requests and escalation need tools; they keep the agent loop. |
| agent.keywords (e.g. emi for 5 lakh at 10% for 3 years) | `config/router.yaml:70` | `agent.keywords` | value `[rate, rates, interest, emi, installment, instalment, ...]` |
| Runner.run | `app/agent.py:488` |  |  |
| safe.emi | `config/conversation.yaml:104` | `safe.emi` | value `EMI: {emi}; total interest: {interest}; total payable: {total}.` |
| step 13: knowledge | `app/chat.py:567` |  | Everything else: retrieval runs in code with the existing relevance gate, then ONE model call with no tools (or the old agent loop when configured). |
| knowledge_path (e.g. what documents do i need to open a savings account) | `config/router.yaml:8` | `knowledge_path` | value `rag_first` |
| Runner.answer | `app/agent.py:468` |  | ONE model call with no tools: the passages are in the prompt. The same verification follows as for the agent. |
| answers.not_found | `config/messages.yaml:52` | `answers.not_found` | value `I don't have that information in the bank's documents. Would you like ` |
| flow suffix and history | `app/chat.py:154` | `config/router.yaml:17` flow_suffix_steps | An open request ends the reply with its next question; the turn is saved to history. |
| outcome and reason code | `app/chat.py:68` |  | Outcome (answered, declined, handoff, error) and intent for the dashboard. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| step 11: rate | rate.words | cfg | `app/chat.py:539` | found (reads) |
| rate.words | lookup_rate | flow |  | not a call (order or data flow) |
| lookup_rate | messages.tenure_not_listed | flow |  | not a call (order or data flow) |
| step 12: agent | agent.keywords | cfg | `app/chat.py:563` | found (reads) |
| agent.keywords | Runner.run | flow |  | not a call (order or data flow) |
| Runner.run | safe.emi | flow |  | not a call (order or data flow) |
| step 13: knowledge | knowledge_path | cfg | `app/chat.py:570` | found (reads) |
| knowledge_path | Runner.answer | flow |  | not a call (order or data flow) |
| Runner.answer | answers.not_found | flow |  | not a call (order or data flow) |
| flow suffix and history | outcome and reason code | flow |  | not a call (order or data flow) |

