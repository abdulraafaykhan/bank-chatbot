# D3. Prompt map: which function loads each prompt, what fills it, which path uses it

Every model prompt is a file in prompts/. app/config.py loads them all at start (load_settings); each prompt is then read by the function shown (found by searching the code for the prompt name). Variables are the {{name}} and {name} placeholders found in the file, with their line. Part 1 of 3.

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
  subgraph g1["agent_blocks.yaml"]
    direction LR
    p_agent_blocks{{"agent_blocks<br/>variables: {{auth_block}} L1,<br/>{{flow_block}} L1, {{docs_block}}<br/>L1, {first_name} L5, {flow_title}<br/>L8<br/>prompts/agent_blocks.yaml:1"}}
    f_app_agent_py__system_prompt["system_prompt<br/>app/agent.py:189"]
    u_agent_path__step_12___Runner_run_builds_["agent path (step 12):<br/>Runner.run builds the system<br/>prompt<br/>app/agent.py:189"]
  end
  subgraph g2["agent_system.txt"]
    direction LR
    p_agent_system{{"agent_system<br/>variables: {{bank_name}} L1,<br/>{{today}} L22, {{auth_block}} L23,<br/>{{flow_block}} L24, {{docs_block}}<br/>L25<br/>prompts/agent_system.txt:1"}}
  end
  subgraph g3["knowledge_answer.txt"]
    direction LR
    p_knowledge_answer{{"knowledge_answer<br/>variables: {{bank_name}} L1,<br/>{{decline_token}} L5, {{passages}}<br/>L7<br/>prompts/knowledge_answer.txt:1"}}
    f_app_chat_py__Chat__step_knowledge["Chat._step_knowledge<br/>app/chat.py:567"]
    u_knowledge_path__step_13___one_call__no_t["knowledge path (step 13):<br/>one call, no tools<br/>app/chat.py:567"]
  end
  loader -->|"loads"| p_agent_blocks
  f_app_agent_py__system_prompt -->|"serves"| u_agent_path__step_12___Runner_run_builds_
  p_agent_blocks -.->|"read at line 208"| f_app_agent_py__system_prompt
  loader -->|"loads"| p_agent_system
  p_agent_system -.->|"read at line 211"| f_app_agent_py__system_prompt
  loader -->|"loads"| p_knowledge_answer
  f_app_chat_py__Chat__step_knowledge -->|"serves"| u_knowledge_path__step_13___one_call__no_t
  p_knowledge_answer -.->|"read at line 579"| f_app_chat_py__Chat__step_knowledge
  class loader,f_app_agent_py__system_prompt,u_agent_path__step_12___Runner_run_builds_,f_app_chat_py__Chat__step_knowledge,u_knowledge_path__step_13___one_call__no_t code
  class p_agent_blocks,p_agent_system,p_knowledge_answer model
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| load_settings | `app/config.py:170` |  | Reads every file in prompts/ into settings.prompts, and refuses to start if a required prompt is missing. |
| agent_blocks (variables: {{auth_block}} L1, {{flow_block}} L1, {{docs_block}} L1, {first_name} L5, {flow_title} L8) | `prompts/agent_blocks.yaml:1` |  | # Variants injected into {{auth_block}}, {{flow_block}}, {{docs_block}} by code. |
| system_prompt | `app/agent.py:189` |  |  |
| agent path (step 12): Runner.run builds the system prompt | `app/agent.py:189` |  | Used by: agent path (step 12): Runner.run builds the system prompt. |
| agent_system (variables: {{bank_name}} L1, {{today}} L22, {{auth_block}} L23, {{flow_block}} L24, {{docs_block}} L25) | `prompts/agent_system.txt:1` |  | You are the virtual assistant of {{bank_name}}, an Indian retail bank. |
| knowledge_answer (variables: {{bank_name}} L1, {{decline_token}} L5, {{passages}} L7) | `prompts/knowledge_answer.txt:1` |  | You answer for {{bank_name}} using ONLY the numbered passages below. |
| Chat._step_knowledge | `app/chat.py:567` |  | Everything else: retrieval runs in code with the existing relevance gate, then ONE model call with no tools (or the old agent loop when configured). |
| knowledge path (step 13): one call, no tools | `app/chat.py:567` |  | Used by: knowledge path (step 13): one call, no tools. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| load_settings | agent_blocks | flow |  | not a call (order or data flow) |
| system_prompt | agent path (step 12): Runner.run builds the system prompt | flow |  | same function |
| agent_blocks | system_prompt | prompt | `app/agent.py:208` | found (the function reads the prompt) |
| load_settings | agent_system | flow |  | not a call (order or data flow) |
| agent_system | system_prompt | prompt | `app/agent.py:211` | found (the function reads the prompt) |
| load_settings | knowledge_answer | flow |  | not a call (order or data flow) |
| Chat._step_knowledge | knowledge path (step 13): one call, no tools | flow |  | same function |
| knowledge_answer | Chat._step_knowledge | prompt | `app/chat.py:579` | found (the function reads the prompt) |

