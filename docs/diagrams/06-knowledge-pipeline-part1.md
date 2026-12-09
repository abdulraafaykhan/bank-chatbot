# D6. Knowledge pipeline (step 13): from the question to a checked answer

Retrieval runs in code with absolute relevance gates. The model sees the passages and writes one short answer; code then checks every number and citation, repairs or quotes the source, and strips internal wording. Part 1 of 5: Search. A dashed box leads to another part; the Table tab lists each hand-off.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart TB
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  subgraph g0["Search"]
    direction TB
    step["Chat._step_knowledge<br/>app/chat.py:567"]
    tool["BoundTool._dispatch<br/>app/tools/registry.py:129"]
    search["search_knowledge<br/>app/rag.py:70"]
    retry["filter retry (category<br/>filter matched nothing)<br/>app/rag.py:70"]
    embed{{"Embeddings.embed<br/>app/ingest/embeddings.py:25"}}
    vector[("vector search<br/>($vectorSearch)<br/>app/rag.py:70")]
  end
  to_p2(["continues in part 2: Search<br/>app/rag.py:45"])
  to_p3(["continues in part 3: Answer<br/>app/tools/registry.py:248"])
  to_p4(["continues in part 4: Verify<br/>app/chat.py:68"])
  step -->|"search_bank_knowledge<br/>(registry.tools[...].invoke)"| tool
  tool -->|"search_knowledge<br/>(callback registered in<br/>Registry._build)"| search
  search -->|"no chunks match the<br/>filter"| retry
  search -->|"embed the question"| embed
  search -->|"aggregate"| vector
  search -->|"expand_query"| to_p2
  search -->|"rrf"| to_p2
  search -->|"parent text"| to_p2
  search -.->|"best vector score"| to_p2
  search -.->|"best keyword score"| to_p2
  tool -->|"fit"| to_p3
  step -->|"passages found"| to_p3
  step -->|"_settle"| to_p4
  class step,tool,search,retry code
  class embed model
  class vector data
  class to_p2,to_p3,to_p4 stub
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| Chat._step_knowledge | `app/chat.py:567` | `config/router.yaml:8` knowledge_path | Step 13: rag_first means retrieval in code, then one call with no tools. |
| BoundTool._dispatch | `app/tools/registry.py:129` | `config/settings.yaml:121` retrieval.max_searches_per_turn<br>`config/settings.yaml:123` retrieval.turn_context_tokens | Validates, counts the search, fits passages to the turn budget, numbers them [n]. |
| search_knowledge | `app/rag.py:70` |  | Hybrid search with filters. |
| filter retry (category filter matched nothing) | `app/rag.py:70` |  | A wrong product or doc_type guess is dropped and the whole library is searched. |
| Embeddings.embed | `app/ingest/embeddings.py:25` | `config/settings.yaml:27` models.embed | Embeds the question. |
| vector search ($vectorSearch) | `app/rag.py:70` | `config/settings.yaml:160` database.vector_index<br>`config/knowledge.yaml:63` retrieval.vector_num_candidates | Atlas vector index on chunks. |
| continues in part 2: Search | `app/rag.py:45` |  | These arrows continue in part 2. |
| continues in part 3: Answer | `app/tools/registry.py:248` |  | These arrows continue in part 3. |
| continues in part 4: Verify | `app/chat.py:68` |  | These arrows continue in part 4. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| Chat._step_knowledge | BoundTool._dispatch | flow |  | not a call (order or data flow) |
| BoundTool._dispatch | search_knowledge | flow |  | not a call (order or data flow) |
| search_knowledge | filter retry (category filter matched nothing) | flow |  | same function |
| search_knowledge | Embeddings.embed | call | `app/rag.py:135` | found (inferred) |
| search_knowledge | vector search ($vectorSearch) | flow |  | same function |
| search_knowledge | continues in part 2: Search | call | `app/rag.py:123` | found (exact) |
| search_knowledge | continues in part 2: Search | call | `app/rag.py:123` | found (exact) |
| search_knowledge | continues in part 2: Search | flow |  | not a call (order or data flow) |
| search_knowledge | continues in part 2: Search | cfg |  | declared |
| search_knowledge | continues in part 2: Search | cfg |  | declared |
| BoundTool._dispatch | continues in part 3: Answer | call | `app/tools/registry.py:174` | found (inferred) |
| Chat._step_knowledge | continues in part 3: Answer | flow |  | not a call (order or data flow) |
| Chat._step_knowledge | continues in part 4: Verify | call | `app/chat.py:581` | found (exact) |

## Hand-offs between parts

| From | Arrow | To | Where |
|---|---|---|---|
| search_knowledge | expand_query | keyword search ($text) with synonyms | part 2 |
| search_knowledge | rrf | rrf | part 2 |
| search_knowledge | parent text | parent sections | part 2 |
| search_knowledge | best vector score | retrieval.min_score | part 2 |
| search_knowledge | best keyword score | retrieval.keyword_min_score | part 2 |
| BoundTool._dispatch | fit | Registry.fit | part 3 |
| Chat._step_knowledge | passages found | Runner.answer | part 3 |
| Chat._step_knowledge | _settle | Chat._settle | part 4 |
