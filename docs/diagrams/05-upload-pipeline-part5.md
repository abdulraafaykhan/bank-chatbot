# D5. Upload pipeline: from the attach button to a Ready file

A customer file is validated and stored at upload, then a background worker parses it, reads images (local OCR first, the vision model only when the cascade decides), compares the readings field by field, chunks, embeds and stores it. The question path is in 05b-upload-question.md. Part 5 of 8: Image cascade. A dashed box leads to another part; the Table tab lists each hand-off.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart TB
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  subgraph g0["Image cascade"]
    direction TB
    vision{{"LLMClient.vision<br/>app/llm.py:312"}}
    p_table{{"vlm_table prompt<br/>prompts/vlm_table.txt:1"}}
    p_shot{{"vlm_screenshot prompt<br/>prompts/vlm_screenshot.txt:1"}}
    compare["compare_fields<br/>app/ingest/fields.py:199"]
    resolve["resolve<br/>app/ingest/fields.py:253"]
  end
  from_p4(["comes from part 4: Image<br/>cascade<br/>app/ingest/images.py:266"])
  to_p6(["continues in part 6: Image<br/>cascade<br/>app/ingest/images.py:244"])
  from_p4 -->|"only when the cascade<br/>says so"| vision
  p_table -->|"table crop"| vision
  p_shot -->|"screenshot crop"| vision
  from_p4 -->|"compare_fields"| compare
  from_p4 -->|"resolve (re-read)"| resolve
  resolve -->|"_ask_field (via<br/>callback)"| to_p6
  class compare,resolve code
  class vision,p_table,p_shot model
  class from_p4,to_p6 stub
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| LLMClient.vision | `app/llm.py:312` | `config/settings.yaml:24` models.vlm_online<br>`config/settings.yaml:88` quotas.vlm_requests_per_day | Vision model with its fallback chain; quota reserved first. |
| vlm_table prompt | `prompts/vlm_table.txt:1` |  | You are reading one cropped region of a bank document: {{doc_hint}}. |
| vlm_screenshot prompt | `prompts/vlm_screenshot.txt:1` |  | You are reading a screenshot sent by a bank customer. Return JSON only. |
| compare_fields | `app/ingest/fields.py:199` | `config/knowledge.yaml:34` images.fields | Per-field comparison of the OCR and vision readings. |
| resolve | `app/ingest/fields.py:253` | `config/knowledge.yaml:50` images.reread | Re-reads a differing field: zoomed OCR, then one question to the model. |
| comes from part 4: Image cascade | `app/ingest/images.py:266` |  | These arrows come from part 4. |
| continues in part 6: Image cascade | `app/ingest/images.py:244` |  | These arrows continue in part 6. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| comes from part 4: Image cascade | LLMClient.vision | flow |  | not a call (order or data flow) |
| vlm_table prompt | LLMClient.vision | flow |  | not a call (order or data flow) |
| vlm_screenshot prompt | LLMClient.vision | flow |  | not a call (order or data flow) |
| comes from part 4: Image cascade | compare_fields | call | `app/ingest/images.py:455` | found (exact) |
| comes from part 4: Image cascade | resolve | call | `app/ingest/images.py:456` | found (exact) |
| resolve | continues in part 6: Image cascade | flow |  | not a call (order or data flow) |

## Hand-offs between parts

| From | Arrow | To | Where |
|---|---|---|---|
| ImageCascade.extract (part 4) | only when the cascade says so | LLMClient.vision | this part |
| ImageCascade.extract (part 4) | compare_fields | compare_fields | this part |
| ImageCascade.extract (part 4) | resolve (re-read) | resolve | this part |
| resolve | _ask_field (via callback) | ImageCascade._ask_field | part 6 |
