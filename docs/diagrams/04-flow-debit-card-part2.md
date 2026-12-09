# D4. Flow state machine: New debit card request

States and questions come from the flow file; the arrows are the code that moves between them (Flows.fast reads each answer, Flows.set_slots checks and stores it, Flows.summary builds the confirmation, Flows.submit runs only after the customer's own "confirm"). Part 2 of 3: Collecting the answers.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart TB
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  fast["Flows.fast<br/>app/flows.py:195"]
  leaves["Flows._leaves_to_router<br/>app/flows.py:268"]
  read["Flows._read_choices<br/>app/flows.py:285"]
  addr["Flows.address_turn<br/>app/flows.py:297"]
  set["Flows.set_slots<br/>app/flows.py:63"]
  ask0("steps[0].question = Which<br/>debit card would you like?<br/>options: Standard, Premium<br/>config/flows/debit_card.yaml:15")
  bad0("steps[0].on_invalid = Please<br/>choose Standard or Premium.<br/>config/flows/debit_card.yaml:20")
  ask1("steps[1].question<br/>options: Address on file,<br/>Different address<br/>config/flows/debit_card.yaml:22")
  bad1("steps[1].on_invalid<br/>config/flows/debit_card.yaml:36")
  ask0 -->|"customer answers"| fast
  fast -.->|"not an allowed option:<br/>the step's own message"| bad0
  ask1 -->|"customer answers"| fast
  fast -.->|"not an allowed option:<br/>the step's own message"| bad1
  fast -->|"is the message for the<br/>open request?"| leaves
  fast -->|"choice step"| read
  fast -->|"address step"| addr
  fast -->|"a valid option or value"| set
  read -->|"values found"| set
  addr -->|"address complete"| set
  class fast,leaves,read,addr,set code
  class ask0,bad0,ask1,bad1 config
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| Flows.fast | `app/flows.py:195` | `config/settings.yaml:66` flow.idle_minutes | Reads an answer to the open question, or confirm, change, cancel; an idle request expires. |
| Flows._leaves_to_router | `app/flows.py:268` | `config/conversation.yaml:68` flow_answer.question_starts | A question, change command, urgent or personal matter, other service or app-help request is not consumed: the router goes on. |
| Flows._read_choices | `app/flows.py:285` |  | Reads the options a sentence names for this step and the next ones; two different options are not an answer. |
| Flows.address_turn | `app/flows.py:297` | `config/messages.yaml:21` flow.address_need | Address step: reads line, city, state and PIN from the text and asks only for what is missing. |
| Flows.set_slots | `app/flows.py:63` |  | Validates each option against the flow file, stores the slot, checks frozen account and duplicates. |
| steps[0].question (options: Standard, Premium) | `config/flows/debit_card.yaml:15` | `steps[0].question` | value `Which debit card would you like?` |
| steps[0].on_invalid | `config/flows/debit_card.yaml:20` | `steps[0].on_invalid` | value `Please choose Standard or Premium.` |
| steps[1].question (options: Address on file, Different address) | `config/flows/debit_card.yaml:22` | `steps[1].question` | value `Should we deliver it to your address on file, or a different address?` |
| steps[1].on_invalid | `config/flows/debit_card.yaml:36` | `steps[1].on_invalid` | value `Please send the address line, city, state and 6-digit PIN code in one ` |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| steps[0].question | Flows.fast | flow |  | not a call (order or data flow) |
| Flows.fast | steps[0].on_invalid | cfg |  | declared |
| steps[1].question | Flows.fast | flow |  | not a call (order or data flow) |
| Flows.fast | steps[1].on_invalid | cfg |  | declared |
| Flows.fast | Flows._leaves_to_router | call | `app/flows.py:252` | found (exact) |
| Flows.fast | Flows._read_choices | call | `app/flows.py:256` | found (exact) |
| Flows.fast | Flows.address_turn | call | `app/flows.py:266` | found (exact) |
| Flows.fast | Flows.set_slots | call | `app/flows.py:265` | found (exact) |
| Flows._read_choices | Flows.set_slots | flow |  | not a call (order or data flow) |
| Flows.address_turn | Flows.set_slots | call | `app/flows.py:330` | found (exact) |

