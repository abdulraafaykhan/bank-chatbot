# D5b. Upload question path (step 9): file-first, summary mode, topic check

What happens when the customer asks about their own file. Contents are shown by code with no model; a summary or a question gets one model call with no tools, and the answer must pass the same checks as any other. Part 1 of 3: Entry and which file. A box that appears in several parts is the same function.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart TB
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  guard["Chat._step_guard<br/>app/chat.py:218"]
  step["Chat._step_upload<br/>app/chat.py:414"]
  docs["documents<br/>app/upload_view.py:17"]
  choose["choose<br/>app/upload_view.py:83"]
  which("file_view.which<br/>config/messages.yaml:85")
  point["pointing<br/>app/upload_view.py:23"]
  bank["is_bank_question<br/>app/upload_view.py:66"]
  guard -->|"file processing started,<br/>then router order"| step
  step -->|"documents"| docs
  step -->|"choose"| choose
  choose -.->|"several files"| which
  step -->|"pointing"| point
  step -->|"no pointer: bank<br/>question?"| bank
  class guard,step,docs,choose,point,bank code
  class which config
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| Chat._step_guard | `app/chat.py:218` |  | Step 3 starts parsing any attached file before the router reaches step 9. |
| Chat._step_upload | `app/chat.py:414` | `config/router.yaml:34` upload.pointers | Step 9: a message about the customer's own file. |
| documents | `app/upload_view.py:17` |  | The files of this session. |
| choose | `app/upload_view.py:83` |  | Which file: one ready file, still processing, or several (ask). |
| file_view.which | `config/messages.yaml:85` | `file_view.which` | "Which file do you mean?" The next message is answered about the file named. |
| pointing | `app/upload_view.py:23` | `config/router.yaml:34` upload.pointers | "this file", "attached", "screenshot" and similar. |
| is_bank_question | `app/upload_view.py:66` | `config/router.yaml:36` upload.bank_words | File-first: a question with no pointer is tried on the file unless it names a bank product, rate or fee. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| Chat._step_guard | Chat._step_upload | flow |  | not a call (order or data flow) |
| Chat._step_upload | documents | call | `app/chat.py:417` | found (exact) |
| Chat._step_upload | choose | call | `app/chat.py:421` | found (exact) |
| choose | file_view.which | cfg |  | declared |
| Chat._step_upload | pointing | call | `app/chat.py:426` | found (exact) |
| Chat._step_upload | is_bank_question | call | `app/chat.py:428` | found (exact) |

