# D8a. Connectivity: core chat, agent, session, tools

One box per module with its purpose (the first line of its docstring). An arrow is an import inside this part; its label is the number of function-to-function call edges found between the two modules (exact or inferred; name-only guesses are left out). Imports to and from modules outside this part are listed in the Table tab. Part 1 of 3: Chat turn and login.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart LR
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  m_app_chat_py["chat.py<br/>app/chat.py:1"]
  m_app_prepass_py["prepass.py<br/>app/prepass.py:1"]
  m_app_reasons_py["reasons.py<br/>app/reasons.py:1"]
  m_app_unsupported_py["unsupported.py<br/>app/unsupported.py:1"]
  m_app_handoff_py["handoff.py<br/>app/handoff.py:1"]
  m_app_session_py["session.py<br/>app/session.py:1"]
  m_app_flows_py["flows.py<br/>app/flows.py:1"]
  m_app_chat_py -->|"6 calls"| m_app_flows_py
  m_app_chat_py -->|"2 calls"| m_app_handoff_py
  m_app_chat_py -->|"1 calls"| m_app_prepass_py
  m_app_chat_py -->|"27 calls"| m_app_reasons_py
  m_app_chat_py -->|"18 calls"| m_app_session_py
  m_app_chat_py -->|"3 calls"| m_app_unsupported_py
  m_app_flows_py -->|"3 calls"| m_app_session_py
  m_app_flows_py -->|"1 calls"| m_app_unsupported_py
  class m_app_chat_py,m_app_prepass_py,m_app_reasons_py,m_app_unsupported_py,m_app_handoff_py,m_app_session_py,m_app_flows_py code
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| chat.py | `app/chat.py:1` |  | Single conversation turn: local state, masked agent, verification and persistence. |
| prepass.py | `app/prepass.py:1` |  | Extract identity locally and remove credentials before persistence or model use. |
| reasons.py | `app/reasons.py:1` |  | Reason codes are set in code where a decision is made and explained from config/reasons.yaml. |
| unsupported.py | `app/unsupported.py:1` |  | Code-only decline for requests the assistant cannot perform; no model call is made. |
| handoff.py | `app/handoff.py:1` |  | The handoff request, shared by the escalate_to_human tool and the "Talk to a representative" button. |
| session.py | `app/session.py:1` |  | Code-owned authentication, hashed OTPs and leased conversation sessions. |
| flows.py | `app/flows.py:1` |  | YAML-guided slots and code-only, idempotent request submission. |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| chat.py | flows.py | import | `app/chat.py:9` | found (import) |
| chat.py | handoff.py | import | `app/chat.py:10` | found (import) |
| chat.py | prepass.py | import | `app/chat.py:15` | found (import) |
| chat.py | reasons.py | import | `app/chat.py:6` | found (import) |
| chat.py | session.py | import | `app/chat.py:18` | found (import) |
| chat.py | unsupported.py | import | `app/chat.py:20` | found (import) |
| flows.py | session.py | import | `app/flows.py:12` | found (import) |
| flows.py | unsupported.py | import | `app/flows.py:13` | found (import) |

## Imports outside this part

| Module | Imports (calls found) | Imported by (calls found) |
|---|---|---|
| `app/chat.py` | `app/agent.py` (6), `app/config.py` (27), `app/ingest/facts.py` (1), `app/ingest/models.py` (3), `app/ingest/store.py` (4), `app/log.py` (31), `app/rag.py` (5), `app/tools/registry.py` (8), `app/upload_view.py` (16), `app/uploads.py` (3) | `app/chat.py` (1), `app/chat.py` (1), `app/chat.py` (1), `app/chat.py` (2), `app/chat.py` (1), `app/chat.py` (1) |
| `app/prepass.py` | `app/log.py` (3) | `app/prepass.py`, `app/prepass.py` (1) |
| `app/reasons.py` | `app/config.py` (3), `app/log.py` (4) | `app/reasons.py` (3), `app/reasons.py` (1), `app/reasons.py` (2), `app/reasons.py` (2), `app/reasons.py` (1), `app/reasons.py` (1), `app/reasons.py` (1) |
| `app/unsupported.py` | `app/config.py` (1) | none |
| `app/handoff.py` | `app/config.py` (2), `app/ingest/models.py` (1), `app/log.py` (1), `app/rag.py` (1) | `app/handoff.py` (1) |
| `app/session.py` | `app/config.py` (10), `app/ingest/models.py` (8), `app/ingest/store.py` (9), `app/log.py` (4), `app/rag.py` (4), `app/uploads.py` (1) | `app/session.py` (5), `app/session.py` (6), `app/session.py` (1), `app/session.py` (1), `app/session.py` (1) |
| `app/flows.py` | `app/config.py` (11), `app/ingest/models.py` (5), `app/log.py` (17), `app/rag.py` (7) | `app/flows.py` (6), `app/flows.py` (1) |
