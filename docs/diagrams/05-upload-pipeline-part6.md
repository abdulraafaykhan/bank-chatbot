# D5. Upload pipeline: from the attach button to a Ready file

A customer file is validated and stored at upload, then a background worker parses it, reads images (local OCR first, the vision model only when the cascade decides), compares the readings field by field, chunks, embeds and stores it. The question path is in 05b-upload-question.md. Part 6 of 8: Image cascade. A dashed box leads to another part; the Table tab lists each hand-off.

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
    field{{"ImageCascade._ask_field<br/>app/ingest/images.py:244"}}
    p_field{{"vlm_field prompt<br/>prompts/vlm_field.txt:1"}}
    flags["field_flags<br/>app/ingest/images.py:189"]
  end
  from_p5(["comes from part 5: Image<br/>cascade<br/>app/ingest/fields.py:253"])
  from_p4(["comes from part 4: Image<br/>cascade<br/>app/ingest/images.py:266"])
  from_p5 -->|"_ask_field (via<br/>callback)"| field
  p_field -->|"prompt"| field
  from_p4 -->|"field_flags"| flags
  class flags code
  class field,p_field model
  class from_p5,from_p4 stub
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| ImageCascade._ask_field | `app/ingest/images.py:244` |  | One field, one cropped and redacted image. |
| vlm_field prompt | `prompts/vlm_field.txt:1` |  | You are reading a small crop of a bank screenshot. Return JSON only. |
| field_flags | `app/ingest/images.py:189` | `config/reasons.yaml:76` flag_codes | Low-trust flags (unverified, mismatch, unreadable). |
| comes from part 5: Image cascade | `app/ingest/fields.py:253` |  | These arrows come from part 5. |
| comes from part 4: Image cascade | `app/ingest/images.py:266` |  | These arrows come from part 4. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| comes from part 5: Image cascade | ImageCascade._ask_field | flow |  | not a call (order or data flow) |
| vlm_field prompt | ImageCascade._ask_field | flow |  | not a call (order or data flow) |
| comes from part 4: Image cascade | field_flags | call | `app/ingest/images.py:463` | found (exact) |

## Hand-offs between parts

| From | Arrow | To | Where |
|---|---|---|---|
| resolve (part 5) | _ask_field (via callback) | ImageCascade._ask_field | this part |
| ImageCascade.extract (part 4) | field_flags | field_flags | this part |
