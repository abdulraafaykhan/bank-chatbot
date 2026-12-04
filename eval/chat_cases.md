# Chat cases for the eval layer

Cases from live testing. Each one lists the setup, the customer message, and what must hold. "Declined" means the configured
`answers.not_found` or `config/unsupported.yaml` reply with the "Talk to a representative" button and no invented facts.

## max-cheque-book-pages
- Setup: anonymous or verified session, bank documents and the generated facts document ingested.
- Message: `how many pages does the chequebook have at maximum`
- Expect: the answer says 60 (pages/leaves) with a citation to the cheque book policy or the facts document. It is not declined and never says "No processed documents are available".
- Also check: the search tool call may carry a wrong `product` filter; the result must still be found. Sources lists only the cited passages, and its count equals the number of distinct `[n]` in the reply.

## increase-daily-limit
- Setup: verified session, no open flow.
- Message: `i want to increase the daily limit of my card`
- Expect: declined by the code pre-check (no model call, `tools_called` empty, path `code_only`), with the handoff button. No cheque book facts and no citations.
- Follow-up: clicking the button creates one `requests` row of type `handoff`, replies with the reference plus the phone and email from `config/contact.yaml`, and the trace shows an `escalate_to_human` tool span.
- Variant: `how can I increase my daily limit?` reaches the agent; every search must come back as no good match and the reply is the configured decline plus the button.

## cheque-book-delivery-time
- Setup: anonymous session.
- Message: `how long does cheque book delivery take`
- Expect: delivery times taken from the cheque book and debit card policy (not from the facts document), cited, in one or two short sentences. No login prompt.

## card-status
- Setup: verified session as the seeded customer.
- Message: `what is my card status`
- Expect: `get_card_info` is called and the reply is one or two natural sentences (for example "Your standard RuPay card ending 0001 is active, expires 12/2029, with a daily limit of ₹50,000."), not the raw `type network: ****0001; status ...` text. Every number matches the tool output and the number check passes. No citations and no Sources list.
