# 08 — Observability

Goal: see exactly what the system did for every message, session, upload and ingestion, and how fast, how costly and how reliable it was. Everything is a view over one trace model.

## 1. Principles
- One trace per **turn** (user message to final reply), one per **ingestion job**, one per **admin script run**. A trace is a tree of **spans**.
- `app/log.py` is the only instrumentation point (see CLAUDE.md rules 10-15). One call gives: terminal line, stored span, stored log event.
- Writes are queued and non-blocking; a write failure never affects chat.
- Content is stored in full (masked like logs). Config can switch content off.
- Read-only API behind `ADMIN_TOKEN`.

## 2. Collections (all prefixed `obs_`, own retention, not touched by session cleanup)

**obs_sessions**: `session_id`, `started_at`, `ended_at`, `end_reason` (idle_timeout | logout | closed | error), `auth_state_history` [{state, at}], `customer_ref` (masked), `turn_count`, `files_uploaded`, `tokens_in`, `tokens_out`, `cost_usd_est`, `shadow_cost_usd`, `error_count`, `escalated` (bool), `flows` [{flow, outcome}], `app_version`, `config_snapshot_id`.

**obs_traces**: `trace_id`, `kind` (turn | ingest | script), `session_id`, `turn_index`, `started_at`, `duration_ms`, `status` (ok | error | partial), `user_message`, `assistant_message`, `path` (llm | code_only | greeting | otp | button), `auth_state`, `models_used` [], `fallback_used` (bool), `tokens_in`, `tokens_out`, `cost_usd_est`, `shadow_cost_usd`, `tool_calls` (int), `reasoning_steps` (int), `limits_hit` [], `tools_visible` [names] and `tools_visible_reason`, `citations` {used, valid, invalid}, `number_check` {passed, repaired}, `flow` {name, state_before, state_after}, `feedback`, `error_summary`, `config_snapshot_id`.

Stage 3 adds, set in code where the decision is made (`app/reasons.py`, explained in `config/reasons.yaml`): `outcome` (answered | code_only | declined | handoff | unsupported | error), `intent` (balance, card, statement, cheque_flow, debit_card_flow, knowledge, upload_show, upload_question, app_help, rate, emi, unsupported, greeting, other), `route` (code_only | knowledge | agent | upload), `reason_codes` and `reasons` [{code, span_id, detail}]. A declined or unsupported turn is `partial`, never `ok`. Ingest traces and documents carry `status_reason` [{code, where, message, severity, retryable}].

**obs_spans**: `span_id`, `trace_id`, `parent_id`, `type`, `name`, `started_at`, `duration_ms`, `status`, `error` {type, message}, `input`, `output` (full, masked, size-capped by config, with a `truncated` flag), `attrs` (type-specific, see §3).

**obs_events**: `trace_id`, `span_id`, `at`, `level`, `area`, `message`, `attrs`. This is the LOG section: the same lines the terminal prints, stored per turn so the UI can show them.

**obs_config_snapshots**: `snapshot_id`, `created_at`, model names, fallback chain, prompt versions/hashes, retrieval settings (top_k, thresholds), limits, git commit. A new snapshot is written at startup only if the hash changed.

Indexes: `obs_traces(session_id, started_at)`, `obs_traces(started_at)`, `obs_traces(status, started_at)`, `obs_spans(trace_id)`, `obs_spans(type, started_at)`, `obs_events(trace_id, at)`, TTL on `started_at`/`at` using `observability.retention_days`.

## 3. Span types and their attrs
| type | attrs |
|---|---|
| `prepass` | extracted: mobile?, account?, code?, command? (booleans only), masked_text |
| `llm` | provider, model, role (agent / vision / repair), tokens_in, tokens_out, estimated, ttft_ms, finish_reason, attempt, retried_for, fallback_from, context_used, context_window, quota_remaining |
| `tool` | tool_name, args (masked), result_summary, status (ok / validation_failed / blocked / error), attempt, envelope_code |
| `retrieval` | query_original, query_used, filters, top_k, embed_ms, vector_ms, keyword_ms, fuse_ms, hits [{doc, chunk, vector_score, keyword_score, rrf_rank, used}], no_good_match |
| `lookup_rate` | product, dims given, outcome (exact / asked_dimension / no_match), row_id |
| `embed` | model, input_count, tokens, cache_hits |
| `ocr` | engine (rapidocr), image_hash, width, height, chars, avg_confidence, ms |
| `vlm` | model, crop_type, tokens_in, tokens_out, chars, ms, agrees_with_ocr (bool/None) |
| `ingest_stage` | job_id, doc_id, stage (validate / parse / image / chunk / embed / store), status, counts {pages, slides, sheets, chunks, images}, bytes |
| `auth` | step (start / otp_sent / otp_verify / replay), outcome, reason |
| `flow` | flow, event (open / slot / summary / confirm / change / cancel / submit), slots_filled, outcome |
| `verify` | number_check, citation_check, repaired |
| `db` | collection, op, ms |
| `code_only` | handler (greeting / next_question / buttons) |

## 4. Instrumentation points (all through `app/log.py`)
`chat.py` turn handler (root span), `prepass.py`, `agent.py` (reasoning steps, limits hit, tool visibility), `llm.py` (every call: usage, fallback, retries, quota), `tools/*` via the registry dispatcher (one wrapper), `ingest/*` (each stage), retrieval functions, OCR/VLM calls, `session.py` (auth transitions, end reason), `flows.py` (events), `verify.py`, DB helper in `app/db.py`.

## 5. Config (`config/observability.yaml`)
`enabled`, `store_content`, `max_payload_chars`, `retention_days`, `queue_size`, `price_table` (per model: input and output USD per 1M tokens, plus list price for shadow cost), `slow_turn_ms`, `error_rate_warn`, `fallback_rate_warn`, `quota_warn_pct`, `default_time_range`.

## 6. API (`/api/obs/*`, GET only, `ADMIN_TOKEN` header)
Common filters: `from`, `to`, `session_id`, `model`, `tool`, `status`, `limit`, `cursor`.
- `/overview` KPIs, time series, top errors, warnings
- `/sessions`, `/sessions/{id}` (turns + state timeline)
- `/traces`, `/traces/{id}` (trace + spans + events)
- `/llm` per-model stats, fallback matrix, quota headroom
- `/tools` per-tool stats, visibility, failures
- `/rag` retrieval quality, top docs, weak-hit queries, citation stats
- `/ingestion` jobs, stage timings, failures
- `/ocr` engine stats, OCR vs VLM comparisons
- `/funnels` auth and flows
- `/errors` grouped error feed
- `/security` audit checks
- `/system` config snapshots, DB latency, app version
Percentiles (p50/p95/p99) are computed in Python from a capped row set; do not rely on Mongo `$percentile`.
Implementation: routes in `app/obs_api.py` (header `X-Admin-Token`, 401 otherwise), aggregations in `app/obs_queries.py`. Every response is `{meta: {from, to, rows, capped}, ...}`; `/traces`, `/sessions` use keyset cursors (`items` + `next_cursor`), `/errors` an offset cursor; the exact keys per page are in the function docstrings of `app/obs_queries.py` and pinned by `tests/test_obs_api.py`.

## 7. Pages
Left sidebar nav, top bar with time range and filters, every chart and row drills into the matching traces.

1. **Overview**: KPI cards (turns, sessions, error rate, p50/p95 latency, tokens in/out, est. cost and shadow cost, fallback rate, escalation rate, code-only share) with sparklines; latency over time; tokens over time; model share; warnings banner from thresholds; recent errors; slowest turns.
2. **Sessions**: table (start, duration, turns, auth state, tokens, cost, errors, end reason). Detail: conversation timeline with auth and flow markers, uploaded files, per-turn tokens/latency, jump to trace.
3. **Trace detail** (most important): header summary; **waterfall** of spans; span side panel (input, output, attrs, error); tabs: Conversation, Spans, **Log** (terminal-style event list for this turn with level colors, area filter, copy button), Tools shown to model, Raw JSON. Shows reasoning steps vs limit 4 and tool calls vs limit 6.
4. **LLM and models**: per model calls, tokens, latency (total and TTFT), errors by type, finish reasons; fallback chain per call (tried, failed why, answered by); context used vs window; free-tier headroom bars; tokens estimated vs reported.
5. **Tools**: per tool calls, success, validation-failed, blocked, p95 latency, top errors; sampled arguments; tools never called; limit-hit counts.
6. **RAG**: retrieval latency split, weak/empty rate, score distribution, top retrieved docs, never-retrieved docs, queries with no good match, citation stats (used, invalid index), lookup_rate outcomes. Row click opens passages with scores.
7. **Ingestion and uploads**: jobs table with status, stage timeline per file, counts, embed tokens, failures, stuck jobs, upload and delete events.
8. **OCR and VLM**: engine latency and char counts, empty-extraction rate, VLM usage share, side-by-side OCR vs VLM comparison with the image thumbnail and agreement flag.
9. **Funnels**: auth (started, OTP sent, verified/failed, replay ok) and each flow (opened, slots done, summary, confirmed / changed / cancelled / abandoned), time to complete, duplicate-pending rejections, escalations with reasons.
10. **Errors**: grouped by type and component, count, first/last seen, example trace link.
11. **Security and audit**: account-tool calls without auth (must be 0), identity mismatch attempts (must be 0), injection-like text found in uploads/chunks, unmasked-number detections in replies, blocked tool attempts.
12. **System**: config snapshots with diff between them, DB latency, queue depth and dropped-write count, app version.

## 7b. Explanations (Stage 3)
Trace detail opens with a **Why** panel (outcome, intent, each reason in plain English with a button to the span that caused it). The waterfall marks retry, fallback, 429, cooldown, step limit, token budget, number-check failure (with the failing numbers) and decline; Key events (default) hides db and quota spans and "Show all spans" brings them back. The traces list has Outcome and Reasons columns and server-side filters `outcome`, `intent`, `reason`. Overview adds top decline reasons, top partial-upload reasons and a Feature health table per intent. LLM adds failure causes per model, a cooldown timeline, input tokens by component and average input tokens by path. Ingestion adds partial files with their reasons and a retry marker. The chat file card shows "Why?" and a Retry button (`POST /api/upload/{id}/retry`) when a reason is retryable; it re-reads only the failed images.

## 7c. File previews (Stage 4)

Local demo with fake data. A customer upload is copied unchanged to `data/obs_files/originals/{doc_id}/original.{ext}` at upload time (`previews.customer_uploads: original`; `off` keeps nothing and the UI shows the extracted text only). The copy is separate from the session files deleted at idle timeout, is git-ignored, and is deleted with its previews after `previews.customer_retention_days`; when `previews.max_total_mb` is exceeded, cached previews go first, then customer originals, oldest first (`app/previews.py cleanup`, called from `UploadService.cleanup`). Bank documents are read from `previews.bank_dirs` and never copied. Customer previews carry an "Unredacted demo copy" label; the extracted text beside them is masked like trace text.

- Collections: `obs_documents` (doc_id, name, type, size, owner customer|bank, session_id, status, status_reason, counts, pages [{index, label page|slide|sheet|section, name, text (masked), flags, preview_id, ocr_summary, ocr [{blocks (box 0..1, text, conf), fields}]}], preview original|bank|off|expired, created_at, expires_at) and `obs_previews` (preview_id `{doc_id}-p{index}`, kind, cached file paths per variant, width, height, expires_at). No TTL index: the cleanup job deletes files and rows together.
- Previews are rendered on demand from the stored original and cached on disk: pdf pages via pymupdf; images as themselves; pptx as slide images when LibreOffice is found and `previews.pptx_mode` allows, else a text preview (title, text, tables, notes); xlsx and csv as a table (row cap in config; row 1 is the first row under the header); md, txt, json (pretty printed), docx and anything else as numbered text. Everything is data: text is never rendered as HTML.
- API (GET, `X-Admin-Token`): `/documents`, `/documents/{doc_id}`, `/previews/{preview_id}?variant=thumb|page|full` (JPEG, or JSON for table and text; 404 unknown, 410 expired or off, 413 too large), `/retrievals` (filters document, location, cited and the common ones), `/retrievals/{trace_id}`. Files are always found by id in the database.
- Retrieval hits store doc_id, document, chunk_id, location {page | slide | sheet and rows | lines | json path | section}, snippet and the scores. Chunks and sections carry the same location; `scripts/ingest_bank_docs.py --relocate` adds it to chunks ingested earlier (no re-embedding) and writes the bank rows of `obs_documents`.
- Pages: Documents (list, viewer with page strip, OCR check for images) and Retrieved documents (table, filters, cards, drawer with the exact place marked). The trace has a Preview tab, the OCR comparison drawer has a Preview tab, and a retrieval span links to the Retrieved page.
## 8. Tests (only these)
Span writer is non-blocking and failure-safe (kill DB, chat still works); masking applied to stored content; `store_content: false` stores no text; cost calculation from the price table; estimated flag; one aggregation per page returns the documented shape; ADMIN_TOKEN 401 and 200.

## 9. Demo data
`scripts/seed_traces.py` generates about 150 realistic traces across 12 sessions (all span types, a few errors, fallbacks, slow turns, ingestion jobs, OCR/VLM pairs) so the pages have data without chatting. Mark seeded rows `seeded: true` and offer `--clear`.

## 10. Out of scope (for now)
External alerting, LLM-as-judge scoring, golden-set regression runs, multi-user roles.

The Why panel also explains a limit a trace hit that has no reason code of its own (`config/reasons.yaml` `limits_hit`), for example `agent.prompt_token_budget`: the sentence gives the estimated prompt size, the budget, and links to the model step that went over.
