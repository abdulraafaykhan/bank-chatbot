# D5b. Upload question path (step 9): file-first, summary mode, topic check

What happens when the customer asks about their own file. Contents are shown by code with no model; a summary or a question gets one model call with no tools, and the answer must pass the same checks as any other. Part 2 of 3: Contents and summaries. A box that appears in several parts is the same function.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart TB
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  step["Chat._step_upload<br/>app/chat.py:414"]
  wants["wants_contents<br/>app/upload_view.py:27"]
  summ["wants_summary<br/>app/upload_view.py:33"]
  render["render<br/>app/upload_view.py:151"]
  header("file_view.header = Here is<br/>what I read in {name}:<br/>config/messages.yaml:88")
  answer_fn["Chat._upload_answer<br/>app/chat.py:453"]
  sitems["summary_items<br/>app/upload_view.py:124"]
  p_sum{{"upload_summary prompt<br/>prompts/upload_summary.txt:1"}}
  looks["looks_like_summary<br/>app/upload_view.py:45"]
  ref["reference_line<br/>app/upload_view.py:58"]
  nosum("answers.not_summarised<br/>config/messages.yaml:60")
  step -->|"wants_contents"| wants
  step -->|"wants_summary"| summ
  step -->|"contents: render"| render
  render -.->|"header text"| header
  step -->|"_upload_answer"| answer_fn
  answer_fn -->|"summary mode"| sitems
  answer_fn -->|"looks_like_summary"| looks
  answer_fn -->|"reference_line"| ref
  looks -.->|"not a summary: decline"| nosum
  class step,wants,summ,render,answer_fn,sitems,looks,ref code
  class header,nosum config
  class p_sum model
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| Chat._step_upload | `app/chat.py:414` | `config/router.yaml:34` upload.pointers | Step 9: a message about the customer's own file. |
| wants_contents | `app/upload_view.py:27` | `config/router.yaml:45` upload.show_words | "show", "extract", "table" ... |
| wants_summary | `app/upload_view.py:33` | `config/router.yaml:43` upload.summary_words | "summarize", "overview" ... |
| render | `app/upload_view.py:151` | `config/router.yaml:49` upload.render_max_chars | Rendered from the stored extraction as a table or text; no model. |
| file_view.header | `config/messages.yaml:88` | `file_view.header` | value `Here is what I read in {name}:` |
| Chat._upload_answer | `app/chat.py:453` |  | Builds the passages, runs the topic check, then one model call. |
| summary_items | `app/upload_view.py:124` |  | Summary mode: the file's own sections in order. |
| upload_summary prompt | `prompts/upload_summary.txt:1` |  | You summarise the customer's own uploaded file using ONLY the text below. |
| looks_like_summary | `app/upload_view.py:45` | `config/router.yaml:38` upload.summary_min_distinct_words<br>`config/router.yaml:39` upload.summary_min_file_share | A summary must be made of the file's own words. |
| reference_line | `app/upload_view.py:58` |  | Adds where the summary came from. |
| answers.not_summarised | `config/messages.yaml:60` | `answers.not_summarised` | value `I couldn't summarise {name} reliably. Would you like me to connect you` |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| Chat._step_upload | wants_contents | call | `app/chat.py:443` | found (exact) |
| Chat._step_upload | wants_summary | call | `app/chat.py:443` | found (exact) |
| Chat._step_upload | render | call | `app/chat.py:447` | found (exact) |
| render | file_view.header | cfg | `app/upload_view.py:202` | found (reads) |
| Chat._step_upload | Chat._upload_answer | call | `app/chat.py:451` | found (exact) |
| Chat._upload_answer | summary_items | call | `app/chat.py:469` | found (exact) |
| Chat._upload_answer | looks_like_summary | call | `app/chat.py:494` | found (exact) |
| Chat._upload_answer | reference_line | call | `app/chat.py:495` | found (exact) |
| looks_like_summary | answers.not_summarised | cfg |  | declared |

