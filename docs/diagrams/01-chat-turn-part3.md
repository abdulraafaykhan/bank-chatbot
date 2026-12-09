# D1. One chat turn end to end

A customer message from the browser to the stored trace, in seven parts that read in order. Each box is a function with its file and line; the numbered arrows run in order, and a note at the top and bottom of a part names the arrow that joins it to its neighbours. Steps 1 to 11 and 13 answer in code (or with one model call that has no tools); step 12 is the only tool loop. Part 3 of 7: The router.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
sequenceDiagram
  autonumber
  box rgb(209,250,229)
    participant chat as Chat._turn<br/>app/chat.py:154
    participant prepass as extract (prepass)<br/>app/prepass.py:24
    participant code as Code reply (steps 1 to 11)<br/>app/chat.py:197
  end
  Note over chat: from part 2
  chat->>prepass: extract: mobile, account, code, PIN
  Note over chat: Router, first step that answers wins<br/>(config/router.yaml order):<br/>1 greeting app/chat.py:202<br/>2 command app/chat.py:209<br/>3 guard app/chat.py:218<br/>4 flow app/chat.py:247<br/>5 flow_start app/chat.py:353<br/>6 account_status app/chat.py:368<br/>7 unsupported app/chat.py:396<br/>8 app_help app/chat.py:405<br/>9 upload app/chat.py:414<br/>10 facts app/chat.py:511<br/>11 rate app/chat.py:532<br/>12 agent app/chat.py:559<br/>13 knowledge app/chat.py:567
  alt steps 1 to 11 answer
  chat->>code: reply from config wording or a tool<br/>run in code
  else step 13 knowledge
  Note over chat: to part 4 (knowledge)
  else step 12 agent
  Note over chat: to part 5 (agent)
  end
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| Chat._turn | `app/chat.py:154` | `config/router.yaml:6` order | Length and empty checks, then the first router step that answers. |
| extract (prepass) | `app/prepass.py:24` |  | Pulls out mobile, account, code and postal PIN; masks the text. |
| Code reply (steps 1 to 11) | `app/chat.py:197` |  | A reply built by code from config wording; no model. |
| Chat._step_greeting (referenced) | `app/chat.py:202` | |  |
| Chat._step_command (referenced) | `app/chat.py:209` | |  |
| Chat._step_guard (referenced) | `app/chat.py:218` | |  |
| Chat._step_flow (referenced) | `app/chat.py:247` | | The login code and an open request: both are answered by code without a model, apart from the replay of held messages. |
| Chat._step_flow_start (referenced) | `app/chat.py:353` | | Starting a request does not depend on the model calling a tool: a verified customer gets the first question, a guest the login prompt. |
| Chat._step_account_status (referenced) | `app/chat.py:368` | | A guest asking for account data gets the login prompt; a verified customer asking only for balance or card details gets the tool run in code. |
| Chat._step_unsupported (referenced) | `app/chat.py:396` | |  |
| Chat._step_app_help (referenced) | `app/chat.py:405` | |  |
| Chat._step_upload (referenced) | `app/chat.py:414` | | A message about the customer's own file: shown from the stored extraction in code, or ONE model call without tools for a question. |
| Chat._step_facts (referenced) | `app/chat.py:511` | | Questions about service options (cheque book pages, card types, address rules) answered from config/flows; the same text the facts document holds. |
| Chat._step_rate (referenced) | `app/chat.py:532` | | A rate question that names a product and a tenure or segment is checked in code: when the table has no such row, code says what is listed and offers a person. |
| Chat._step_agent (referenced) | `app/chat.py:559` | | Rates, EMI, statements, service requests and escalation need tools; they keep the agent loop. |
| Chat._step_knowledge (referenced) | `app/chat.py:567` | | Everything else: retrieval runs in code with the existing relevance gate, then ONE model call with no tools (or the old agent loop when configured). |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| Chat._turn | extract (prepass) | call | `app/chat.py:161` | found (exact) |
| Chat._turn | Code reply (steps 1 to 11) | flow |  | not a call (order or data flow) |

