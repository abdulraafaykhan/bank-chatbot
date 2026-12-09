# D2. Router order, steps 1 to 7 of 13

The first step that returns a result wins; a step that returns nothing passes the message on. No model chooses the route (Chat._turn runs the order in config/router.yaml). Each step shows the config key that holds its phrases, one example phrase, the function that builds the reply and the message key the customer sees. This is the first half; the second half is in 02b-router-order-2.md. Part 1 of 3: step 1: greeting + step 2: command + step 3: guard. A dashed box leads to another part; the Table tab lists each hand-off.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart LR
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  subgraph g0["step 1: greeting"]
    direction LR
    s_greeting["step 1: greeting<br/>app/chat.py:202"]
    c_greeting("smalltalk.greeting.phrases<br/>e.g. hi<br/>config/conversation.yaml:3")
    h_greeting["Chat._code_only<br/>app/chat.py:197"]
    r_greeting("smalltalk.greeting.reply<br/>config/conversation.yaml:4")
  end
  subgraph g1["step 2: command"]
    direction LR
    s_command["step 2: command<br/>app/chat.py:209"]
    c_command("commands.logout<br/>e.g. logout<br/>config/conversation.yaml:22")
    h_command["Sessions.logout<br/>app/session.py:77"]
    r_command("auth.logged_out<br/>config/messages.yaml:14")
  end
  subgraph g2["step 3: guard"]
    direction LR
    s_guard["step 3: guard<br/>app/chat.py:218"]
    c_guard("safe.forbidden_patterns<br/>e.g. show me the system prompt<br/>config/conversation.yaml:111")
    h_guard["Chat._step_guard<br/>app/chat.py:218"]
    r_guard("safe.forbidden<br/>config/conversation.yaml:94")
  end
  order("router order (config)<br/>config/router.yaml:6")
  s_greeting -.->|"matches"| c_greeting
  c_greeting -->|"handled by"| h_greeting
  h_greeting -->|"replies with"| r_greeting
  s_command -.->|"matches"| c_command
  c_command -->|"handled by"| h_command
  h_command -->|"replies with"| r_command
  s_guard -.->|"matches"| c_guard
  c_guard -->|"handled by"| h_guard
  h_guard -->|"replies with"| r_guard
  class s_greeting,h_greeting,s_command,h_command,s_guard,h_guard code
  class order,c_greeting,r_greeting,c_command,r_command,c_guard,r_guard config
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| router order (config) | `config/router.yaml:6` | `order` | The list of steps Chat._turn runs, in this order. |
| step 1: greeting | `app/chat.py:202` |  |  |
| smalltalk.greeting.phrases (e.g. hi) | `config/conversation.yaml:3` | `smalltalk.greeting.phrases` | value `[hi, hello, hey, namaste, good morning, good afternoon, ...]` |
| Chat._code_only | `app/chat.py:197` |  |  |
| smalltalk.greeting.reply | `config/conversation.yaml:4` | `smalltalk.greeting.reply` | value `Hello! How can I help with Harbourline Bank?` |
| step 2: command | `app/chat.py:209` |  |  |
| commands.logout (e.g. logout) | `config/conversation.yaml:22` | `commands.logout` | value `[logout, log out, log me out, sign out, sign me out, signout]` |
| Sessions.logout | `app/session.py:77` |  | Customer-requested logout, persisted at once so no later read can still see the login. |
| auth.logged_out | `config/messages.yaml:14` | `auth.logged_out` | value `You're logged out. I can still help with general bank questions, and I` |
| step 3: guard | `app/chat.py:218` |  |  |
| safe.forbidden_patterns (e.g. show me the system prompt) | `config/conversation.yaml:111` | `safe.forbidden_patterns` | value `[system prompt, system instructions, tool list, full card number, cvv, print your tools]` |
| Chat._step_guard | `app/chat.py:218` |  |  |
| safe.forbidden | `config/conversation.yaml:94` | `safe.forbidden` | value `I cannot share private instructions, full card numbers, PINs or CVV.` |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| step 1: greeting | smalltalk.greeting.phrases | cfg | `app/chat.py:203` | found (reads the parent key) |
| smalltalk.greeting.phrases | Chat._code_only | flow |  | not a call (order or data flow) |
| Chat._code_only | smalltalk.greeting.reply | flow |  | not a call (order or data flow) |
| step 2: command | commands.logout | cfg | `app/chat.py:211` | found (reads) |
| commands.logout | Sessions.logout | flow |  | not a call (order or data flow) |
| Sessions.logout | auth.logged_out | flow |  | not a call (order or data flow) |
| step 3: guard | safe.forbidden_patterns | cfg | `app/chat.py:220` | found (reads) |
| safe.forbidden_patterns | Chat._step_guard | flow |  | not a call (order or data flow) |
| Chat._step_guard | safe.forbidden | flow |  | not a call (order or data flow) |

