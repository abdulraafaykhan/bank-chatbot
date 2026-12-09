# D3. Prompt map: which function loads each prompt, what fills it, which path uses it

Every model prompt is a file in prompts/. app/config.py loads them all at start (load_settings); each prompt is then read by the function shown (found by searching the code for the prompt name). Variables are the {{name}} and {name} placeholders found in the file, with their line. Part 2 of 3.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart LR
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  subgraph g0["Loader"]
    direction LR
    loader["load_settings<br/>app/config.py:170"]
  end
  subgraph g1["repair.txt"]
    direction LR
    p_repair{{"repair<br/>variables: {{bad_numbers}} L1,<br/>{{sentence}} L2, {{decline_token}}<br/>L5, {{sources}} L6<br/>prompts/repair.txt:1"}}
    f_app_agent_py__Runner__repair["Runner._repair<br/>app/agent.py:334"]
    u_repair_of_one_failing_sentence_after_the["repair of one failing<br/>sentence after the number<br/>check<br/>app/agent.py:334"]
  end
  subgraph g2["upload_answer.txt"]
    direction LR
    p_upload_answer{{"upload_answer<br/>variables: {{decline_token}} L5,<br/>{{passages}} L7<br/>prompts/upload_answer.txt:1"}}
    f_app_chat_py__Chat__upload_answer["Chat._upload_answer<br/>app/chat.py:453"]
    u_upload_question_path__step_9_["upload question path (step<br/>9)<br/>app/chat.py:453"]
  end
  subgraph g3["upload_summary.txt"]
    direction LR
    p_upload_summary{{"upload_summary<br/>variables: {{decline_token}} L4,<br/>{{passages}} L5<br/>prompts/upload_summary.txt:1"}}
  end
  loader -->|"loads"| p_repair
  f_app_agent_py__Runner__repair -->|"serves"| u_repair_of_one_failing_sentence_after_the
  p_repair -.->|"read at line 345"| f_app_agent_py__Runner__repair
  loader -->|"loads"| p_upload_answer
  f_app_chat_py__Chat__upload_answer -->|"serves"| u_upload_question_path__step_9_
  p_upload_answer -.->|"read at line 500"| f_app_chat_py__Chat__upload_answer
  loader -->|"loads"| p_upload_summary
  p_upload_summary -.->|"read at line 492"| f_app_chat_py__Chat__upload_answer
  class loader,f_app_agent_py__Runner__repair,u_repair_of_one_failing_sentence_after_the,f_app_chat_py__Chat__upload_answer,u_upload_question_path__step_9_ code
  class p_repair,p_upload_answer,p_upload_summary model
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| load_settings | `app/config.py:170` |  | Reads every file in prompts/ into settings.prompts, and refuses to start if a required prompt is missing. |
| repair (variables: {{bad_numbers}} L1, {{sentence}} L2, {{decline_token}} L5, {{sources}} L6) | `prompts/repair.txt:1` |  | One sentence of your answer failed a check: {{bad_numbers}}. |
| Runner._repair | `app/agent.py:334` |  | Rewrite the one failing sentence from the passages it cites. None (then a decline) when that is not possible. |
| repair of one failing sentence after the number check | `app/agent.py:334` |  | Used by: repair of one failing sentence after the number check. |
| upload_answer (variables: {{decline_token}} L5, {{passages}} L7) | `prompts/upload_answer.txt:1` |  | You answer a question about the customer's own uploaded file using ONLY the text below. |
| Chat._upload_answer | `app/chat.py:453` |  | Answer from the customer's file. With optional=True the file is only a first try: anything but a grounded passage match returns None and the normal route goes on. |
| upload question path (step 9) | `app/chat.py:453` |  | Used by: upload question path (step 9). |
| upload_summary (variables: {{decline_token}} L4, {{passages}} L5) | `prompts/upload_summary.txt:1` |  | You summarise the customer's own uploaded file using ONLY the text below. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| load_settings | repair | flow |  | not a call (order or data flow) |
| Runner._repair | repair of one failing sentence after the number check | flow |  | same function |
| repair | Runner._repair | prompt | `app/agent.py:345` | found (the function reads the prompt) |
| load_settings | upload_answer | flow |  | not a call (order or data flow) |
| Chat._upload_answer | upload question path (step 9) | flow |  | same function |
| upload_answer | Chat._upload_answer | prompt | `app/chat.py:500` | found (the function reads the prompt) |
| load_settings | upload_summary | flow |  | not a call (order or data flow) |
| upload_summary | Chat._upload_answer | prompt | `app/chat.py:492` | found (the function reads the prompt) |

