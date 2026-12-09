# D2. Router order, steps 8 to 13 of 13

The first step that returns a result wins; a step that returns nothing passes the message on. No model chooses the route (Chat._turn runs the order in config/router.yaml). Each step shows the config key that holds its phrases, one example phrase, the function that builds the reply and the message key the customer sees. This is the second half; steps 1 to 7 are in 02-router-order.md. Part 1 of 2: step 8: app_help + step 9: upload + step 10: facts. A dashed box leads to another part; the Table tab lists each hand-off.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart LR
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  subgraph g0["step 8: app_help"]
    direction LR
    s_app_help["step 8: app_help<br/>app/chat.py:405"]
    c_app_help("app_help[file_types]<br/>e.g. what file types can i upload<br/>config/router.yaml:27")
    h_app_help["Chat._step_app_help<br/>app/chat.py:405"]
    r_app_help("help.file_types = I can read<br/>these file types:<br/>{extensions}.<br/>config/messages.yaml:79")
  end
  subgraph g1["step 9: upload"]
    direction LR
    s_upload["step 9: upload<br/>app/chat.py:414"]
    c_upload("upload.pointers<br/>e.g. summarize this file<br/>config/router.yaml:34")
    h_upload["Chat._upload_answer<br/>app/chat.py:453"]
    r_upload("file_view.header = Here is<br/>what I read in {name}:<br/>config/messages.yaml:88")
  end
  subgraph g2["step 10: facts"]
    direction LR
    s_facts["step 10: facts<br/>app/chat.py:511"]
    c_facts("facts.slot_words<br/>e.g. how many pages can a cheque<br/>book have<br/>config/router.yaml:57")
    h_facts["slot_line<br/>app/ingest/facts.py:15"]
    r_facts("help.facts = {title}: {line}<br/>config/messages.yaml:81")
  end
  order("router order (config)<br/>config/router.yaml:6")
  prev["steps 1 to 7 passed<br/>(02-router-order.md)<br/>app/chat.py:396"]
  s_app_help -.->|"matches"| c_app_help
  c_app_help -->|"handled by"| h_app_help
  h_app_help -->|"replies with"| r_app_help
  s_upload -.->|"matches"| c_upload
  c_upload -->|"handled by"| h_upload
  h_upload -->|"replies with"| r_upload
  s_facts -.->|"matches"| c_facts
  c_facts -->|"handled by"| h_facts
  h_facts -->|"replies with"| r_facts
  class prev,s_app_help,h_app_help,s_upload,h_upload,s_facts,h_facts code
  class order,c_app_help,r_app_help,c_upload,r_upload,c_facts,r_facts config
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| router order (config) | `config/router.yaml:6` | `order` | The list of steps Chat._turn runs, in this order. |
| steps 1 to 7 passed (02-router-order.md) | `app/chat.py:396` |  | Reached only when steps 1 to 7 returned nothing. |
| step 8: app_help | `app/chat.py:405` |  |  |
| app_help[file_types] (e.g. what file types can i upload) | `config/router.yaml:27` | `app_help[file_types]` |  |
| Chat._step_app_help | `app/chat.py:405` |  |  |
| help.file_types | `config/messages.yaml:79` | `help.file_types` | value `I can read these file types: {extensions}.` |
| step 9: upload | `app/chat.py:414` |  | A message about the customer's own file: shown from the stored extraction in code, or ONE model call without tools for a question. |
| upload.pointers (e.g. summarize this file) | `config/router.yaml:34` | `upload.pointers` | value `[\b(this/that/attached/uploaded/my)\s+(file/document/doc/pdf/image/picture/photo/screenshot/attachment/slip/receipt)\b, \b(attached/uploaded/attachment)\b, \b(screenshot/image/picture/photo)\b, \bthis (says/shows/means/one)\b]` |
| Chat._upload_answer | `app/chat.py:453` |  | Answer from the customer's file. With optional=True the file is only a first try: anything but a grounded passage match returns None and the normal route goes on. |
| file_view.header | `config/messages.yaml:88` | `file_view.header` | value `Here is what I read in {name}:` |
| step 10: facts | `app/chat.py:511` |  | Questions about service options (cheque book pages, card types, address rules) answered from config/flows; the same text the facts document holds. |
| facts.slot_words (e.g. how many pages can a cheque book have) | `config/router.yaml:57` | `facts.slot_words` |  |
| slot_line | `app/ingest/facts.py:15` |  | The "- slot: ..." line for one flow step; shared with the router so a question gets the same words the facts document holds. |
| help.facts | `config/messages.yaml:81` | `help.facts` | value `{title}: {line}` |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| step 8: app_help | app_help[file_types] | cfg | `app/chat.py:412` | found (reads) |
| app_help[file_types] | Chat._step_app_help | flow |  | not a call (order or data flow) |
| Chat._step_app_help | help.file_types | flow |  | not a call (order or data flow) |
| step 9: upload | upload.pointers | cfg |  | declared |
| upload.pointers | Chat._upload_answer | flow |  | not a call (order or data flow) |
| Chat._upload_answer | file_view.header | flow |  | not a call (order or data flow) |
| step 10: facts | facts.slot_words | cfg | `app/chat.py:525` | found (reads) |
| facts.slot_words | slot_line | flow |  | not a call (order or data flow) |
| slot_line | help.facts | flow |  | not a call (order or data flow) |

