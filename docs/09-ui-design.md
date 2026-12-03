# 09 — UI design (chat and observability)

This replaces the UI rules in `docs/06`. The current static HTML UI is dropped and rebuilt in React. The goal is a calm, trustworthy, properly designed product that would look good in a portfolio.

## 1. Stack
Vite + React 19, React Router, @tanstack/react-query, recharts, react-markdown + remark-gfm, lucide-react, Inter (variable) and JetBrains Mono (variable) via fontsource. Plain CSS with CSS Modules. No UI kit, no Tailwind. One build, served by FastAPI.

## 2. Design tokens (`frontend/src/styles/tokens.css`)
Everything visual is a CSS variable. Light and dark themes, switched by `data-theme` (default follows the system, toggle in the header, remembered in localStorage).
- **Brand**: deep harbour navy and a teal accent; warm neutral greys. Avoid default blue links and stock-template looks.
- **Semantic colors**: surface, surface-raised, border, text, text-muted, brand, accent, success, warning, danger, info; each with a soft background variant for badges.
- **Data colors**: a 6-color categorical set that works in light and dark and for color-blind users; one sequential scale.
- **Type**: Inter for UI; JetBrains Mono for logs, JSON and numbers in tables. Scale 12 / 13 / 14 / 16 / 20 / 28.
- **Space** 4px scale; **radius** 6 / 10 / 16; two shadow levels; transitions 120-180ms; respect `prefers-reduced-motion`.
- Contrast AA in both themes. Visible focus ring.

## 3. Shared components (`frontend/src/components/`)
Button, IconButton, Input, Select, Badge/StatusPill, Card, KpiCard (with sparkline), DataTable (sortable, sticky header, row click, pagination), Tabs, Drawer/SidePanel, Tooltip, EmptyState, ErrorState, Skeleton, Toast, JsonViewer (collapsible, copy), LogViewer, Waterfall, TimeRangePicker, ThemeToggle, Spinner. Each documented by use in at least one screen; no unused components.

## 4. Chat UI (`/`)
- Centered column, max width about 760px; full-height layout; sticky composer; works from 360px up.
- Header: Harbourline wordmark, login chip (Guest / Verified with masked account), live token counter, theme toggle, menu.
- Messages: clear user vs assistant styles, avatar or marker, timestamp on hover. Sent messages appear instantly. Assistant text rendered as Markdown with well-styled tables, lists and code.
- Citation chips `[n]` open a side panel or popover with the passage and document name.
- Tool/status line while working (for example "Looking up rates", "Reading your document"), a typing indicator, and **the composer is never locked while the model is thinking**.
- Option buttons (flow choices, confirm / change / cancel) as clear chips; disabled once used.
- Attachments: cards with file icon, name, size and status; an x to remove BEFORE sending; after sending, the cards stay visible and openable (images preview in a lightbox). Drag and drop plus a paperclip button; upload progress and processing status.
- Empty state: greeting and 4 suggested questions (rates, EMI, balance, cheque book).
- Error and retry states that are friendly and specific (rate limited, model fallback in use, upload failed).
- Idle timeout notice with a "Start a new chat" button.
- Every click and UI action is sent to `/api/ui-event` (existing behavior).

## 5. Observability UI (`/observability`)
- App shell: collapsible left sidebar (the 12 pages in `docs/08` §7), top bar with time range, filters, refresh, and live-tail toggle. First visit asks for the admin token (kept in memory only).
- Dense but readable: 13px base text in tables, tabular numbers, right-aligned numeric columns, mono for IDs, with copy buttons.
- KPI row at the top of the overview; charts below in a responsive grid; consistent chart styling from tokens (axes muted, tooltips, legends, no rainbow).
- **Trace detail layout**: summary header; left waterfall (bars colored by span type, error spans in danger color, durations on the bar); right side panel with span input / output / attrs; tabs for Conversation, Spans, Log, Tools shown, Raw JSON. The **Log** tab looks like a terminal: monospace, level colors, area chips, filter box, copy all.
- Status shown with color AND an icon or text label (not color alone).
- Every table has search, sort and filter; every number that is a rate shows its count on hover.
- Every page has a loading skeleton, an empty state that says what to do ("No traces in this range"), and an error state with retry.
- Desktop-first, but usable at 768px; the sidebar becomes a drawer below 900px. At 360px the tables scroll horizontally inside their card; nothing else overflows.

## 6. Verification (Playwright)
For every changed screen, take screenshots at 360px and 1280px in light and dark. Check: no overlap, no clipped text, no horizontal page scroll, focus ring visible, empty and error states render. Fix what you see before reporting. Save screenshots to `data/screenshots/` and list the screens checked in the reply.
