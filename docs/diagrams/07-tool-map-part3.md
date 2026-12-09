# D7. Tool map: every tool, where it is registered, who may call it

All tools are registered in Registry._build. Registry.visible decides which ones a model is shown for the session's login and request state; the tools in observability.account_tools also re-check the verified session when they run (BoundTool._dispatch), so visibility is never the only guard. Part 3 of 5: Uploaded files.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart LR
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  subgraph g0["Who may see it (Registry.visible)"]
    direction LR
    build["Registry._build<br/>app/tools/registry.py:314"]
    uploads["Session has uploaded files<br/>app/tools/registry.py:273"]
  end
  subgraph g1["Tools"]
    direction LR
    t_search_my_documents["search_my_documents<br/>app/tools/registry.py:317"]
    t_list_my_documents["list_my_documents<br/>app/tools/registry.py:318"]
    t_delete_my_documents["delete_my_documents<br/>app/tools/registry.py:319"]
  end
  subgraph g2["What each tool runs"]
    direction LR
    c_app_rag_py__search_knowledge["search_knowledge<br/>app/rag.py:70"]
    c_app_tools_registry_py__Registry_files["Registry.files<br/>app/tools/registry.py:395"]
    c_app_tools_registry_py__Registry_delete["Registry.delete<br/>app/tools/registry.py:399"]
  end
  build -->|"registers"| t_search_my_documents
  uploads -->|"sees"| t_search_my_documents
  build -->|"registers"| t_list_my_documents
  uploads -->|"sees"| t_list_my_documents
  build -->|"registers"| t_delete_my_documents
  uploads -->|"sees"| t_delete_my_documents
  t_search_my_documents -->|"runs"| c_app_rag_py__search_knowledge
  t_list_my_documents -->|"runs"| c_app_tools_registry_py__Registry_files
  t_delete_my_documents -->|"runs"| c_app_tools_registry_py__Registry_delete
  class build,uploads,t_search_my_documents,t_list_my_documents,t_delete_my_documents,c_app_rag_py__search_knowledge,c_app_tools_registry_py__Registry_files,c_app_tools_registry_py__Registry_delete code
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| Registry._build | `app/tools/registry.py:314` |  | The registration table. |
| Session has uploaded files | `app/tools/registry.py:273` |  | Adds search_my_documents, list_my_documents, delete_my_documents. |
| search_my_documents | `app/tools/registry.py:317` |  |  |
| list_my_documents | `app/tools/registry.py:318` |  |  |
| delete_my_documents | `app/tools/registry.py:319` |  |  |
| search_knowledge | `app/rag.py:70` |  |  |
| Registry.files | `app/tools/registry.py:395` |  |  |
| Registry.delete | `app/tools/registry.py:399` |  |  |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| Registry._build | search_my_documents | flow |  | not a call (order or data flow) |
| Session has uploaded files | search_my_documents | flow |  | not a call (order or data flow) |
| Registry._build | list_my_documents | flow |  | not a call (order or data flow) |
| Session has uploaded files | list_my_documents | flow |  | not a call (order or data flow) |
| Registry._build | delete_my_documents | flow |  | not a call (order or data flow) |
| Session has uploaded files | delete_my_documents | flow |  | not a call (order or data flow) |
| search_my_documents | search_knowledge | flow |  | not a call (order or data flow) |
| list_my_documents | Registry.files | flow |  | not a call (order or data flow) |
| delete_my_documents | Registry.delete | flow |  | not a call (order or data flow) |

