# D2. Router order, steps 1 to 7 of 13

The first step that returns a result wins; a step that returns nothing passes the message on. No model chooses the route (Chat._turn runs the order in config/router.yaml). Each step shows the config key that holds its phrases, one example phrase, the function that builds the reply and the message key the customer sees. This is the first half; the second half is in 02b-router-order-2.md. Part 2 of 3: step 4: flow + step 5: flow_start + step 6: account_status +. A dashed box leads to another part; the Table tab lists each hand-off.

Colours: green = decided by code, blue = decided by config, orange = prompt or model, grey = data store.

```mermaid
flowchart LR
  classDef code fill:#d1fae5,stroke:#047857,color:#064e3b
  classDef config fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef model fill:#ffedd5,stroke:#c2410c,color:#7c2d12
  classDef data fill:#e5e7eb,stroke:#4b5563,color:#111827
  classDef stub fill:#ffffff,stroke:#6b7280,color:#374151,stroke-dasharray:5 4
  subgraph g0["step 4: flow"]
    direction LR
    s_flow["step 4: flow<br/>app/chat.py:247"]
    c_flow("commands.resend = [resend]<br/>e.g. resend (or any 6 digits while<br/>a code is awaited)<br/>config/conversation.yaml:20")
    h_flow["Chat._fixed_result<br/>app/chat.py:236"]
    r_flow("auth.otp_sent<br/>config/messages.yaml:6")
  end
  subgraph g1["step 5: flow_start"]
    direction LR
    s_flow_start["step 5: flow_start<br/>app/chat.py:353"]
    c_flow_start("triggers<br/>e.g. i want to request a cheque<br/>book<br/>config/flows/chequebook.yaml:7")
    h_flow_start["Chat._open_flow<br/>app/chat.py:338"]
    r_flow_start("steps[0].question<br/>config/flows/chequebook.yaml:14")
  end
  subgraph g2["step 6: account_status"]
    direction LR
    s_account_status["step 6: account_status<br/>app/chat.py:368"]
    c_account_status("account_status<br/>e.g. what is my balance<br/>config/router.yaml:21")
    h_account_status["Registry.balance<br/>app/tools/registry.py:356"]
    r_account_status("account.balance<br/>config/messages.yaml:32")
  end
  subgraph g3["step 7: unsupported"]
    direction LR
    s_unsupported["step 7: unsupported<br/>app/chat.py:396"]
    c_unsupported("topics[change_limit]<br/>e.g. increase my daily limit<br/>config/unsupported.yaml:9")
    h_unsupported["decline<br/>app/unsupported.py:12"]
    r_unsupported("reply<br/>config/unsupported.yaml:3")
  end
  s_flow -.->|"matches"| c_flow
  c_flow -->|"handled by"| h_flow
  h_flow -->|"replies with"| r_flow
  s_flow_start -.->|"matches"| c_flow_start
  c_flow_start -->|"handled by"| h_flow_start
  h_flow_start -->|"replies with"| r_flow_start
  s_account_status -.->|"matches"| c_account_status
  c_account_status -->|"handled by"| h_account_status
  h_account_status -->|"replies with"| r_account_status
  s_unsupported -.->|"matches"| c_unsupported
  c_unsupported -->|"handled by"| h_unsupported
  h_unsupported -->|"replies with"| r_unsupported
  class s_flow,h_flow,s_flow_start,h_flow_start,s_account_status,h_account_status,s_unsupported,h_unsupported code
  class c_flow,r_flow,c_flow_start,r_flow_start,c_account_status,r_account_status,c_unsupported,r_unsupported config
```

## Nodes

| Node | File:line | Config key | What it does |
|---|---|---|---|
| step 4: flow | `app/chat.py:247` |  | The login code and an open request: both are answered by code without a model, apart from the replay of held messages. |
| commands.resend (e.g. resend (or any 6 digits while a code is awaited)) | `config/conversation.yaml:20` | `commands.resend` | value `[resend]` |
| Chat._fixed_result | `app/chat.py:236` |  |  |
| auth.otp_sent | `config/messages.yaml:6` | `auth.otp_sent` | value `I've sent a 6-digit code to your registered mobile number. Enter it to` |
| step 5: flow_start | `app/chat.py:353` |  | Starting a request does not depend on the model calling a tool: a verified customer gets the first question, a guest the login prompt. |
| triggers (e.g. i want to request a cheque book) | `config/flows/chequebook.yaml:7` | `triggers` | value `[\b(request/apply/applying/order/reorder/issue/send me/get me/give me)\b.{0,40}\b(cheque ?books?/chekbook)\b, \b((i/we)\b.{0,12}\b(want/need/would like/wish)/id like)\b.{0,40}\b(cheque ?books?/chekbook)\b, \b(can/could/may) (i/we) (get/have/order/request/apply for)\b.{0,40}\b(cheque ?books?/chekbook)\b, ^(a /one )?(new/another) (cheque ?books?/chekbook)( please)?$]` |
| Chat._open_flow | `app/chat.py:338` |  | Start the request exactly as the model's set-slots tool would (same checks, audit and first question), but without waiting for the model to call it. |
| steps[0].question | `config/flows/chequebook.yaml:14` | `steps[0].question` | value `How many pages would you like in your cheque book?` |
| step 6: account_status | `app/chat.py:368` |  | A guest asking for account data gets the login prompt; a verified customer asking only for balance or card details gets the tool run in code. |
| account_status (e.g. what is my balance) | `config/router.yaml:21` | `account_status` |  |
| Registry.balance | `app/tools/registry.py:356` |  |  |
| account.balance | `config/messages.yaml:32` | `account.balance` | value `Your account {account} has a balance of {balance} as of {as_of}.` |
| step 7: unsupported | `app/chat.py:396` |  |  |
| topics[change_limit] (e.g. increase my daily limit) | `config/unsupported.yaml:9` | `topics[change_limit]` |  |
| decline | `app/unsupported.py:12` |  | {topic, reply} when the message asks for an unsupported action (a keyword and a synonym), else None. |
| reply | `config/unsupported.yaml:3` | `reply` | value `I can't handle {topic} in chat. Our team can help you with that.` |

**Arrows**

| From | To | Kind | Call site | Check |
|---|---|---|---|---|
| step 4: flow | commands.resend | cfg | `app/chat.py:266` | found (reads) |
| commands.resend | Chat._fixed_result | flow |  | not a call (order or data flow) |
| Chat._fixed_result | auth.otp_sent | flow |  | not a call (order or data flow) |
| step 5: flow_start | triggers | cfg |  | declared |
| triggers | Chat._open_flow | flow |  | not a call (order or data flow) |
| Chat._open_flow | steps[0].question | flow |  | not a call (order or data flow) |
| step 6: account_status | account_status | cfg | `app/chat.py:382` | found (reads) |
| account_status | Registry.balance | flow |  | not a call (order or data flow) |
| Registry.balance | account.balance | flow |  | not a call (order or data flow) |
| step 7: unsupported | topics[change_limit] | cfg |  | declared |
| topics[change_limit] | decline | flow |  | not a call (order or data flow) |
| decline | reply | flow |  | not a call (order or data flow) |

