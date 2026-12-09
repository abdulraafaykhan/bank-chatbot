# D5b. Upload question path (step 9): file-first, summary mode, topic check

What happens when the customer asks about their own file. Contents are shown by code with no model; a summary or a question gets one model call with no tools, and the answer must pass the same checks as any other. Part 3 of 3: Questions about the file. A box that appears in several parts is the same function.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart TB
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  answer_fn["Chat._upload_answer<br/>app/chat.py:453"]
  items["items<br/>app/upload_view.py:117"]
  search["search_knowledge<br/>app/rag.py:70"]
  best["_best_sections<br/>app/rag.py:280"]
  topic["missing_topic<br/>app/upload_view.py:73"]
  nofile("answers.not_in_file<br/>config/messages.yaml:61")
  answer["Runner.answer<br/>app/agent.py:468"]
  p_ans{{"upload_answer prompt<br/>prompts/upload_answer.txt:1"}}
  conclude["Runner._conclude<br/>app/agent.py:532"]
  empty("file_view.empty<br/>config/messages.yaml:87")
  settle["Chat._settle<br/>app/chat.py:68"]
  answer_fn -->|"small file"| items
  answer_fn -->|"large file<br/>(search_my_documents)"| search
  search -->|"weak match"| best
  answer_fn -->|"missing_topic"| topic
  topic -.->|"a word is missing:<br/>decline"| nofile
  answer_fn -->|"Runner.answer"| answer
  p_ans -->|"questions"| answer
  answer -->|"_conclude"| conclude
  answer_fn -.->|"no rows: unreadable"| empty
  answer_fn -->|"_settle"| settle
  class answer_fn,items,search,best,topic,answer,conclude,settle code
  class nofile,empty config
  class p_ans model
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| Chat._upload_answer | `app/chat.py:453` |  | Builds the passages, runs the topic check, then one model call. |
| items | `app/upload_view.py:117` | `config/router.yaml:48` upload.whole_file_tokens | A small file is sent whole. |
| search_knowledge | `app/rag.py:70` | `config/settings.yaml:113` retrieval.upload_min_score<br>`config/settings.yaml:114` retrieval.upload_keyword_min_score | A larger file: search only this session's chunks. |
| _best_sections | `app/rag.py:280` | `config/settings.yaml:117` retrieval.section_min_score | Weak match: the file's best-matching sections. |
| missing_topic | `app/upload_view.py:73` | `config/router.yaml:41` upload.topic_ignored_words | Every distinctive word of the question must appear in the passages. |
| answers.not_in_file | `config/messages.yaml:61` | `answers.not_in_file` | value `I couldn't find that in your file ({name}). Would you like me to conne` |
| Runner.answer | `app/agent.py:468` | `config/settings.yaml:177` llm.max_output_tokens | One call, no tools; the passages are in the prompt. |
| upload_answer prompt | `prompts/upload_answer.txt:1` |  | You answer a question about the customer's own uploaded file using ONLY the text below. |
| Runner._conclude | `app/agent.py:532` | `config/settings.yaml:185` verify.tolerance_abs | Number and citation check; the topic check again on the cited passages. |
| file_view.empty | `config/messages.yaml:87` | `file_view.empty` | Unreadable file: said plainly, with reason code unreadable_image. |
| Chat._settle | `app/chat.py:68` |  | Outcome of a reply a model composed. The reason codes were set where each decision was made (agent, breaker, tools). |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| Chat._upload_answer | items | call | `app/chat.py:472` | found (exact) |
| Chat._upload_answer | search_knowledge | flow |  | not a call (order or data flow) |
| search_knowledge | _best_sections | flow |  | not a call (order or data flow) |
| Chat._upload_answer | missing_topic | call | `app/chat.py:477` | found (exact) |
| missing_topic | answers.not_in_file | cfg |  | declared |
| Chat._upload_answer | Runner.answer | call | `app/chat.py:500` | found (inferred) |
| upload_answer prompt | Runner.answer | flow |  | not a call (order or data flow) |
| Runner.answer | Runner._conclude | call | `app/agent.py:485` | found (exact) |
| Chat._upload_answer | file_view.empty | cfg | `app/chat.py:466` | found (reads) |
| Chat._upload_answer | Chat._settle | call | `app/chat.py:502` | found (exact) |

