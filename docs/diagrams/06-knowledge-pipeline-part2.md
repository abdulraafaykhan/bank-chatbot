# D6. Knowledge pipeline (step 13): from the question to a checked answer

Retrieval runs in code with absolute relevance gates. The model sees the passages and writes one short answer; code then checks every number and citation, repairs or quotes the source, and strips internal wording. Part 2 of 5: Search. A dashed box leads to another part; the Table tab lists each hand-off.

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
    keyword["keyword search ($text) with<br/>synonyms<br/>app/rag.py:45"]
    rrf["rrf<br/>app/rag.py:56"]
    rerank["optional local rerank<br/>app/rag.py:70"]
    parent[("parent sections<br/>app/db.py:82")]
    gate_v("retrieval.min_score = 0.83<br/>config/settings.yaml:128")
    gate_k("retrieval.keyword_min_score<br/>= 2.5<br/>config/settings.yaml:129")
  end
  from_p1(["comes from part 1: Search<br/>app/rag.py:70"])
  to_p3(["continues in part 3: Answer<br/>config/messages.yaml:52"])
  from_p1 -->|"expand_query"| keyword
  from_p1 -->|"rrf"| rrf
  rrf -->|"if enabled"| rerank
  from_p1 -->|"parent text"| parent
  from_p1 -.->|"best vector score"| gate_v
  from_p1 -.->|"best keyword score"| gate_k
  gate_v -->|"both gates fail"| to_p3
  class keyword,rrf,rerank code
  class gate_v,gate_k config
  class parent data
  class from_p1,to_p3 stub
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| keyword search ($text) with synonyms | `app/rag.py:45` | `config/knowledge.yaml:73` retrieval.query_synonyms | The text index matches words only, so synonym groups are expanded. |
| rrf | `app/rag.py:56` | `config/settings.yaml:107` retrieval.rrf_k | Reciprocal rank fusion of the two candidate lists. |
| optional local rerank | `app/rag.py:70` | `config/settings.yaml:33` features.reranker | Off by default. |
| parent sections | `app/db.py:82` | `config/settings.yaml:110` retrieval.context_token_budget | A hit expands to its parent section within the context budget. |
| retrieval.min_score | `config/settings.yaml:128` | `retrieval.min_score` | Best vector score must reach this to answer (bank documents). |
| retrieval.keyword_min_score | `config/settings.yaml:129` | `retrieval.keyword_min_score` | Or the best keyword score must reach this. |
| comes from part 1: Search | `app/rag.py:70` |  | These arrows come from part 1. |
| continues in part 3: Answer | `config/messages.yaml:52` | `answers.not_found` | These arrows continue in part 3. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| comes from part 1: Search | keyword search ($text) with synonyms | call | `app/rag.py:123` | found (exact) |
| comes from part 1: Search | rrf | call | `app/rag.py:170` | found (exact) |
| rrf | optional local rerank | flow |  | not a call (order or data flow) |
| comes from part 1: Search | parent sections | flow |  | not a call (order or data flow) |
| comes from part 1: Search | retrieval.min_score | cfg | `app/rag.py:227` | found (reads) |
| comes from part 1: Search | retrieval.keyword_min_score | cfg | `app/rag.py:227` | found (reads) |
| retrieval.min_score | continues in part 3: Answer | flow |  | not a call (order or data flow) |

## Hand-offs between parts

| From | Arrow | To | Where |
|---|---|---|---|
| search_knowledge (part 1) | expand_query | keyword search ($text) with synonyms | this part |
| search_knowledge (part 1) | rrf | rrf | this part |
| search_knowledge (part 1) | parent text | parent sections | this part |
| search_knowledge (part 1) | best vector score | retrieval.min_score | this part |
| search_knowledge (part 1) | best keyword score | retrieval.keyword_min_score | this part |
| retrieval.min_score | both gates fail | answers.not_found | part 3 |
