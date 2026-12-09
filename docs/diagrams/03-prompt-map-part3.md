# D3. Prompt map: which function loads each prompt, what fills it, which path uses it

Every model prompt is a file in prompts/. app/config.py loads them all at start (load_settings); each prompt is then read by the function shown (found by searching the code for the prompt name). Variables are the {{name}} and {name} placeholders found in the file, with their line. Part 3 of 3.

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
  subgraph g1["vlm_field.txt"]
    direction LR
    p_vlm_field{{"vlm_field<br/>variables: {{field}} L2<br/>prompts/vlm_field.txt:1"}}
    f_app_ingest_images_py__ImageCascade__ask_field["ImageCascade._ask_field<br/>app/ingest/images.py:244"]
    u_re_read_of_one_differing_field["re-read of one differing<br/>field<br/>app/ingest/images.py:244"]
    f_app_ingest_fields_py__resolve["resolve<br/>app/ingest/fields.py:253"]
  end
  subgraph g2["vlm_screenshot.txt"]
    direction LR
    p_vlm_screenshot{{"vlm_screenshot<br/>variables: no variables<br/>prompts/vlm_screenshot.txt:1"}}
    f_app_ingest_images_py__ImageCascade_extract["ImageCascade.extract<br/>app/ingest/images.py:266"]
    u_image_cascade__customer_uploads_and_bank["image cascade (customer<br/>uploads and bank ingest)<br/>app/ingest/images.py:266"]
  end
  subgraph g3["vlm_table.txt"]
    direction LR
    p_vlm_table{{"vlm_table<br/>variables: {{doc_hint}} L1<br/>prompts/vlm_table.txt:1"}}
  end
  loader -->|"loads"| p_vlm_field
  f_app_ingest_images_py__ImageCascade__ask_field -->|"serves"| u_re_read_of_one_differing_field
  p_vlm_field -.->|"read at line 253"| f_app_ingest_images_py__ImageCascade__ask_field
  f_app_ingest_fields_py__resolve -->|"serves"| u_re_read_of_one_differing_field
  p_vlm_field -.->|"read at line 271"| f_app_ingest_fields_py__resolve
  loader -->|"loads"| p_vlm_screenshot
  f_app_ingest_images_py__ImageCascade_extract -->|"serves"| u_image_cascade__customer_uploads_and_bank
  p_vlm_screenshot -.->|"read at line 405"| f_app_ingest_images_py__ImageCascade_extract
  loader -->|"loads"| p_vlm_table
  p_vlm_table -.->|"read at line 405"| f_app_ingest_images_py__ImageCascade_extract
  class loader,f_app_ingest_images_py__ImageCascade__ask_field,u_re_read_of_one_differing_field,f_app_ingest_fields_py__resolve,f_app_ingest_images_py__ImageCascade_extract,u_image_cascade__customer_uploads_and_bank code
  class p_vlm_field,p_vlm_screenshot,p_vlm_table model
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| load_settings | `app/config.py:170` |  | Reads every file in prompts/ into settings.prompts, and refuses to start if a required prompt is missing. |
| vlm_field (variables: {{field}} L2) | `prompts/vlm_field.txt:1` |  | You are reading a small crop of a bank screenshot. Return JSON only. |
| ImageCascade._ask_field | `app/ingest/images.py:244` |  | One question to the model about one field, on a redacted crop; the answer, or None. |
| re-read of one differing field | `app/ingest/images.py:244` |  | Used by: re-read of one differing field. |
| resolve | `app/ingest/fields.py:253` |  | Re-read each mismatching field with local OCR on a zoomed crop; if that settles nothing, ask the model about that one field. |
| vlm_screenshot (variables: no variables) | `prompts/vlm_screenshot.txt:1` |  | You are reading a screenshot sent by a bank customer. Return JSON only. |
| ImageCascade.extract | `app/ingest/images.py:266` |  | `embedded` is a picture inside a document whose text is already extracted: only table or form content is worth the model. |
| image cascade (customer uploads and bank ingest) | `app/ingest/images.py:266` |  | Used by: image cascade (customer uploads and bank ingest). |
| vlm_table (variables: {{doc_hint}} L1) | `prompts/vlm_table.txt:1` |  | You are reading one cropped region of a bank document: {{doc_hint}}. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| load_settings | vlm_field | flow |  | not a call (order or data flow) |
| ImageCascade._ask_field | re-read of one differing field | flow |  | same function |
| vlm_field | ImageCascade._ask_field | prompt | `app/ingest/images.py:253` | found (the function reads the prompt) |
| resolve | re-read of one differing field | flow |  | not a call (order or data flow) |
| vlm_field | resolve | prompt | `app/ingest/fields.py:271` | found (the function reads the prompt) |
| load_settings | vlm_screenshot | flow |  | not a call (order or data flow) |
| ImageCascade.extract | image cascade (customer uploads and bank ingest) | flow |  | same function |
| vlm_screenshot | ImageCascade.extract | prompt | `app/ingest/images.py:405` | found (the function reads the prompt) |
| load_settings | vlm_table | flow |  | not a call (order or data flow) |
| vlm_table | ImageCascade.extract | prompt | `app/ingest/images.py:405` | found (the function reads the prompt) |

