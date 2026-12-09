# D8a. Connectivity: core chat, agent, session, tools

One box per module with its purpose (the first line of its docstring). An arrow is an import inside this part; its label is the number of function-to-function call edges found between the two modules (exact or inferred; name-only guesses are left out). Imports to and from modules outside this part are listed in the Table tab. Part 2 of 3: Agent and tools.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart LR
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  m_app_agent_py["agent.py<br/>app/agent.py:1"]
  m_app_breaker_py["breaker.py<br/>app/breaker.py:1"]
  m_app_verify_py["verify.py<br/>app/verify.py:1"]
  m_app_tools_registry_py["registry.py<br/>app/tools/registry.py:1"]
  m_app_names_py["names.py<br/>app/names.py:1"]
  m_app_money_py["money.py<br/>app/money.py:1"]
  m_app_rag_py["rag.py<br/>app/rag.py:1"]
  m_app_agent_py -->|"11 calls"| m_app_breaker_py
  m_app_agent_py -->|"2 calls"| m_app_names_py
  m_app_agent_py -->|"8 calls"| m_app_tools_registry_py
  m_app_agent_py -->|"3 calls"| m_app_verify_py
  m_app_rag_py -->|"2 calls"| m_app_money_py
  m_app_rag_py -->|"5 calls"| m_app_names_py
  m_app_tools_registry_py -->|"6 calls"| m_app_money_py
  m_app_tools_registry_py -->|"11 calls"| m_app_rag_py
  class m_app_agent_py,m_app_breaker_py,m_app_verify_py,m_app_tools_registry_py,m_app_names_py,m_app_money_py,m_app_rag_py code
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| agent.py | `app/agent.py:1` |  | One bounded CrewAI agent per turn, provider fallback and grounded output. |
| breaker.py | `app/breaker.py:1` |  | Per-model circuit breaker and per-minute headroom for the agent model chain. |
| verify.py | `app/verify.py:1` |  | Validate numbers and citations against tool evidence before showing a reply. |
| registry.py | `app/tools/registry.py:1` |  | Typed, audited tools with code-enforced visibility and call budgets. |
| names.py | `app/names.py:1` |  | Tolerant name matching: case, spacing, hyphens, plurals and one-character typos never hide a product, a tenure unit or a segment the customer named. |
| money.py | `app/money.py:1` |  | Integer-paise money operations; models never do arithmetic. |
| rag.py | `app/rag.py:1` |  | Tenant-filtered hybrid retrieval and exact structured-rate lookup. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| agent.py | breaker.py | import | `app/agent.py:19` | found (import) |
| agent.py | names.py | import | `app/agent.py:28` | found (import) |
| agent.py | registry.py | import | `app/agent.py:25` | found (import) |
| agent.py | verify.py | import | `app/agent.py:29` | found (import) |
| rag.py | money.py | import | `app/rag.py:16` | found (import) |
| rag.py | names.py | import | `app/rag.py:17` | found (import) |
| registry.py | money.py | import | `app/tools/registry.py:17` | found (import) |
| registry.py | rag.py | import | `app/tools/registry.py:19` | found (import) |

## Imports outside this part

| Module | Imports (calls found) | Imported by (calls found) |
|---|---|---|
| `app/agent.py` | `app/config.py` (16), `app/ingest/models.py` (1), `app/llm.py` (8), `app/log.py` (38), `app/obs.py` (7), `app/prepass.py`, `app/reasons.py` (3), `app/upload_view.py` (2), `app/usage.py` (1) | `app/agent.py` (6), `app/agent.py` (3), `app/agent.py` (1), `app/agent.py` (1) |
| `app/breaker.py` | `app/config.py` (2), `app/log.py` (1), `app/reasons.py` (1) | none |
| `app/verify.py` | `app/config.py` (4) | none |
| `app/tools/registry.py` | `app/config.py` (14), `app/flows.py` (6), `app/handoff.py` (1), `app/ingest/models.py` (4), `app/log.py` (15), `app/reasons.py` (2), `app/session.py` (6), `app/uploads.py` (2) | `app/tools/registry.py` (8), `app/tools/registry.py` (2), `app/tools/registry.py` |
| `app/names.py` | `app/config.py` (2) | `app/names.py` (6) |
| `app/money.py` | `app/config.py` (3) | `app/money.py` (1), `app/money.py` (1), `app/money.py` (1) |
| `app/rag.py` | `app/config.py` (13), `app/ingest/embeddings.py` (2), `app/ingest/models.py` (1), `app/ingest/store.py` (9), `app/llm.py`, `app/locations.py` (1), `app/log.py` (7) | `app/rag.py` (5), `app/rag.py` (7), `app/rag.py` (1), `app/rag.py` (4), `app/rag.py` (1), `app/rag.py` (1), `app/rag.py` (2), `app/rag.py` (1) |
