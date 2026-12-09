# D4. Flow state machine: Cheque book request

States and questions come from the flow file; the arrows are the code that moves between them (Flows.fast reads each answer, Flows.set_slots checks and stores it, Flows.summary builds the confirmation, Flows.submit runs only after the customer's own "confirm"). Part 3 of 3: Confirm and submit.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart TB
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  set["Flows.set_slots<br/>app/flows.py:63"]
  summary["Flows.summary<br/>app/flows.py:119"]
  pending[("pending_actions<br/>app/db.py:71")]
  fast["Flows.fast<br/>app/flows.py:195"]
  submit["Flows.submit<br/>app/flows.py:150"]
  requests[("requests<br/>app/db.py:72")]
  audit[("audit_log<br/>app/db.py:76")]
  cancel["Flows.cancel<br/>app/flows.py:51"]
  buttons("confirm_buttons = [Confirm,<br/>Change, Cancel]<br/>config/flows/chequebook.yaml:50")
  change("change_buttons = [Pages,<br/>Delivery, Address]<br/>config/flows/chequebook.yaml:51")
  done("success_template<br/>config/flows/chequebook.yaml:52")
  summary_text("summary_template<br/>config/flows/chequebook.yaml:45")
  set -->|"all slots filled"| summary
  summary -.->|"summary text"| summary_text
  summary -.->|"put"| pending
  summary -.->|"AWAITING_CONFIRM"| buttons
  fast -->|"'confirm' typed by the<br/>customer"| submit
  submit -.->|"insert once (idempotency<br/>key)"| requests
  submit -.->|"audit event"| audit
  submit -.->|"reply"| done
  fast -.->|"'change' restarts one<br/>step"| change
  fast -->|"'cancel'"| cancel
  class set,summary,fast,submit,cancel code
  class buttons,change,done,summary_text config
  class pending,requests,audit data
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| Flows.set_slots | `app/flows.py:63` |  | Validates each option against the flow file, stores the slot, checks frozen account and duplicates. |
| Flows.summary | `app/flows.py:119` |  | Builds the summary and a pending action that expires. |
| pending_actions | `app/db.py:71` |  | MongoDB collection |
| Flows.fast | `app/flows.py:195` | `config/settings.yaml:66` flow.idle_minutes | Reads an answer to the open question, or confirm, change, cancel; an idle request expires. |
| Flows.submit | `app/flows.py:150` |  | Idempotent insert of the request; only after the customer's own confirm. |
| requests | `app/db.py:72` |  | MongoDB collection |
| audit_log | `app/db.py:76` |  | MongoDB collection |
| Flows.cancel | `app/flows.py:51` | `config/messages.yaml:28` flow.cancelled | Drops the open request and its pending action. |
| confirm_buttons | `config/flows/chequebook.yaml:50` | `confirm_buttons` | value `[Confirm, Change, Cancel]` |
| change_buttons | `config/flows/chequebook.yaml:51` | `change_buttons` | value `[Pages, Delivery, Address]` |
| success_template | `config/flows/chequebook.yaml:52` | `success_template` | value `Your cheque book request is submitted. Reference: {ref_no}. Expected b` |
| summary_template | `config/flows/chequebook.yaml:45` | `summary_template` | value `Please confirm your cheque book request:
- Pages: {pages}
- Delivery: ` |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| Flows.set_slots | Flows.summary | call | `app/flows.py:116` | found (exact) |
| Flows.summary | summary_template | cfg |  | declared |
| Flows.summary | pending_actions | data | `app/flows.py:144` | found (write) |
| Flows.summary | confirm_buttons | cfg |  | declared |
| Flows.fast | Flows.submit | call | `app/flows.py:219` | found (exact) |
| Flows.submit | requests | data | `app/flows.py:177` | found (read) |
| Flows.submit | audit_log | data | `app/flows.py:189` | found (write) |
| Flows.submit | success_template | cfg |  | declared |
| Flows.fast | change_buttons | cfg |  | declared |
| Flows.fast | Flows.cancel | call | `app/flows.py:205` | found (exact) |

