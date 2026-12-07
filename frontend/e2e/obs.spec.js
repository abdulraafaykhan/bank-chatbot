import { expect, test } from '@playwright/test';
import { TOKEN, goto, openObs, shoot, stub, ui, unstub } from './helpers.js';

const META = { from: '', to: '', rows: { traces: 0, spans: 0 }, capped: [] };
const EMPTY_LIST = { meta: META, items: [], next_cursor: null };

// ---------------------------------------------------------------- a) shell, token prompt, time range, Overview

test.describe('a) shell and overview', () => {
  test('token gate rejects a wrong token and keeps the right one in memory only', async ({ page }) => {
    await page.goto('/observability');
    await expect(page.getByRole('heading', { name: ui.obs.token_title })).toBeVisible();
    await shoot(page, 'obs-a-token-gate');
    await page.getByLabel(ui.obs.token_label).fill('wrong');
    await page.getByRole('button', { name: ui.obs.token_submit }).click();
    await expect(page.getByRole('alert')).toContainText(ui.obs.token_bad);
    await page.getByLabel(ui.obs.token_label).fill(TOKEN);
    await page.getByRole('button', { name: ui.obs.token_submit }).click();
    await expect(page.getByRole('heading', { level: 1, name: ui.obs.pages[0] })).toBeVisible();
    expect(await page.evaluate(() => JSON.stringify([localStorage, sessionStorage]) + document.cookie)).not.toContain(TOKEN);
    await page.reload();
    await expect(page.getByRole('heading', { name: ui.obs.token_title })).toBeVisible();
  });

  test('overview shows nine KPI cards with sparklines, charts, model share and tables', async ({ page }) => {
    await openObs(page);
    await expect(page.getByTestId('kpi')).toHaveCount(9);
    await expect(page.getByRole('img', { name: /trend/ })).toHaveCount(9);
    await expect(page.locator('.recharts-line').first()).toBeVisible();
    await expect(page.getByRole('table', { name: ui.obs.slowest })).toBeVisible();
    await expect(page.getByText(ui.obs.demo).first()).toBeVisible();
    await shoot(page, 'obs-a-overview');
  });

  test('overview drills into traces from a KPI card, a chart point, model share and a row', async ({ page }) => {
    await openObs(page);
    await page.getByTestId('kpi').filter({ hasText: ui.obs.kpi_error_rate }).click();
    await expect(page).toHaveURL(/\/observability\/traces\?.*status=error/);
    await expect(page.getByRole('table', { name: ui.obs.pages[2] })).toBeVisible();
    await openObs(page);
    await page.getByRole('link', { name: 'qwen/qwen3.8-27b' }).first().click();
    await expect(page).toHaveURL(/model=qwen/);
    await openObs(page);
    await page.getByRole('table', { name: ui.obs.slowest }).getByRole('link').first().click();
    await expect(page).toHaveURL(/\/observability\/traces\/r-/);
    await openObs(page);
    await page.locator('.recharts-wrapper').first().click({ position: { x: 300, y: 100 } });
    await expect(page).toHaveURL(/\/observability\/traces\?.*from=/);
  });

  test('time range, filters and live tail live in the URL', async ({ page }) => {
    await openObs(page, '?range=24h');
    await page.getByLabel(ui.obs.range).selectOption('7d');
    await expect(page).toHaveURL(/range=7d/);
    await page.getByRole('button', { name: new RegExp(ui.obs.filters) }).click();
    await page.getByLabel(ui.obs.filter_model, { exact: true }).fill('gpt-oss');
    await expect(page).toHaveURL(/model=gpt-oss/);
    await page.getByRole('button', { name: ui.obs.live }).click();
    await expect(page).toHaveURL(/live=1/);
    await expect(page.getByRole('button', { name: ui.obs.live })).toHaveAttribute('aria-pressed', 'true');
    await page.getByRole('button', { name: ui.obs.clear }).click();
    await expect(page).not.toHaveURL(/model=/);
  });

  test('overview empty and error states', async ({ page }) => {
    await openObs(page);
    await stub(page, '**/api/obs/overview*', { meta: META, kpis: { turns: 0 }, series: [], sparklines: {}, model_share: [], warnings: [], recent_errors: [], slowest_turns: [] });
    await page.getByRole('button', { name: ui.obs.refresh }).click();
    await expect(page.getByRole('heading', { name: ui.obs.no_data })).toBeVisible();
    await shoot(page, 'obs-a-overview-empty');
    await unstub(page, '**/api/obs/overview*');
    await stub(page, '**/api/obs/overview*', {}, 500);
    await page.getByRole('button', { name: ui.obs.refresh }).click();
    await expect(page.getByRole('alert')).toContainText(ui.obs.load_error);
    await shoot(page, 'obs-a-overview-error');
  });
});

// ---------------------------------------------------------------- c) LLM, tools, RAG

test.describe('c) llm, tools and rag', () => {
  test('LLM page: model table, fallback matrix and chains, quota headroom, click-through', async ({ page }) => {
    await openObs(page);
    await goto(page, 3);
    const table = page.getByRole('table', { name: ui.obs.models_table });
    await expect(table).toBeVisible();
    await expect(page.getByRole('table', { name: ui.obs.fallback_matrix })).toBeVisible();
    await expect(page.getByRole('table', { name: ui.obs.fallback_chains }).getByText(ui.obs.demo).first()).toBeVisible();
    await expect(page.getByText(ui.obs.quota_title)).toBeVisible();
    await expect(page.getByText(/first-token|ttft/i)).toHaveCount(0);
    await shoot(page, 'obs-c-llm');
    await page.getByLabel(`${ui.obs.filter_by} ${ui.obs.col_health}`).selectOption(ui.obs.has_errors);
    await table.getByRole('link').first().click();
    await expect(page).toHaveURL(/\/observability\/traces\?.*model=/);
  });

  test('Tools page: outcomes per tool, never called, limits, sampled arguments', async ({ page }) => {
    await openObs(page);
    await goto(page, 4);
    const table = page.getByRole('table', { name: ui.obs.tools_table });
    await expect(table).toBeVisible();
    await expect(page.getByRole('heading', { name: ui.obs.never_called }).first()).toBeVisible();
    await expect(page.getByRole('table', { name: ui.obs.sampled_args })).toBeVisible();
    await shoot(page, 'obs-c-tools');
    await table.getByRole('link').first().click();
    await expect(page).toHaveURL(/\/observability\/traces\?.*tool=/);
  });

  test('RAG page: score chart, searches table and the passages panel', async ({ page }) => {
    await openObs(page);
    await goto(page, 5);
    await expect(page.getByRole('heading', { name: ui.obs.score_title })).toBeVisible();
    await expect(page.getByRole('table', { name: ui.obs.searches_table })).toBeVisible();
    await shoot(page, 'obs-c-rag');
    await page.getByRole('button', { name: ui.obs.show_passages }).first().click();
    const panel = page.getByRole('dialog', { name: ui.obs.search_passages });
    await expect(panel.getByRole('table', { name: ui.obs.search_passages })).toBeVisible();
    await expect(panel).toContainText(ui.obs.col_vector);
    await shoot(page, 'obs-c-rag-passages');
    await page.keyboard.press('Escape');
    await expect(panel).toHaveCount(0);
  });

  test('LLM, tools and RAG empty and error states', async ({ page }) => {
    await openObs(page);
    for (const [index, pattern, body, title] of [
      [3, '**/api/obs/llm*', { meta: META, models: [], fallback_matrix: [], fallback_chains: [], context: [], quota_headroom: [], tokens: { estimated: { calls: 0, tokens: 0 }, reported: { calls: 0, tokens: 0 } } }, ui.obs.no_model_calls],
      [4, '**/api/obs/tools*', { meta: META, tools: [], never_called: [], limit_hits: {}, visibility: {} }, ui.obs.no_tool_calls],
      [5, '**/api/obs/rag*', { meta: META, retrieval: { searches: 0, weak_rate: 0, empty_rate: 0, latency_ms: {} }, score_distribution: [], top_docs: [], never_retrieved: [], weak_queries: [], recent_searches: [], citations: { used: 0, valid: 0, invalid: 0, traces_with_invalid: 0 }, lookup_rate: { exact: 0, asked_dimension: 0, no_match: 0, invalid: 0 } }, ui.obs.no_searches],
    ]) {
      await goto(page, index);
      await stub(page, pattern, body);
      await page.getByRole('button', { name: ui.obs.refresh }).click();
      await expect(page.getByRole('heading', { name: title })).toBeVisible();
      await shoot(page, `obs-c-empty-${index}`);
      await unstub(page, pattern);
      await stub(page, pattern, {}, 500);
      await page.getByRole('button', { name: ui.obs.refresh }).click();
      await expect(page.getByRole('alert')).toContainText(ui.obs.load_error);
      await unstub(page, pattern);
    }
  });
});

// ---------------------------------------------------------------- d) ingestion, OCR, funnels, errors, security, system

test.describe('d) ingestion, ocr, funnels, errors, security, system', () => {
  test('Ingestion page: jobs, stage timeline panel, timings, uploads', async ({ page }) => {
    await openObs(page);
    await goto(page, 6);
    await expect(page.getByRole('table', { name: ui.obs.jobs_table })).toBeVisible();
    await expect(page.getByRole('table', { name: ui.obs.stage_timings })).toBeVisible();
    await shoot(page, 'obs-d-ingestion');
    await page.getByRole('button', { name: /\d+ stages/ }).first().click();
    const panel = page.getByRole('dialog');
    await expect(panel.getByText(ui.obs.stage_timeline).first()).toBeVisible();
    await shoot(page, 'obs-d-ingestion-stages');
    await page.keyboard.press('Escape');
    await page.getByRole('table', { name: ui.obs.jobs_table }).getByRole('link').first().click();
    await expect(page).toHaveURL(/\/observability\/traces\/r-/);
  });

  test('OCR and VLM page: texts side by side, image hash and size, no thumbnail', async ({ page }) => {
    await openObs(page);
    await goto(page, 7);
    await expect(page.getByRole('table', { name: ui.obs.compare_table })).toBeVisible();
    await expect(page.locator('img')).toHaveCount(0);
    await shoot(page, 'obs-d-ocr');
    // A comparison the models agreed on, with one value settled by a re-read.
    await page.getByRole('table', { name: ui.obs.compare_table }).locator('tbody tr').filter({ has: page.getByText(ui.obs.agree, { exact: true }) }).getByRole('button', { name: ui.obs.show_texts }).first().click();
    const panel = page.getByRole('dialog', { name: ui.obs.compare_title });
    await expect(panel.getByRole('heading', { name: ui.obs.field_table })).toBeVisible();
    await expect(panel.getByRole('table', { name: ui.obs.field_table })).toContainText(ui.obs.resolved_reread);
    await expect(panel.getByRole('heading', { name: new RegExp('^' + ui.obs.ocr_text) })).toBeHidden();
    await shoot(page, 'obs-d-ocr-fields');
    await panel.getByText(ui.obs.raw_texts).click();
    await expect(panel.getByRole('heading', { name: new RegExp('^' + ui.obs.ocr_text) })).toBeVisible();
    await expect(panel.getByRole('heading', { name: new RegExp('^' + ui.obs.vlm_text) })).toBeVisible();
    await expect(panel.locator('pre').first()).toContainText('Tenure');
    await expect(panel).toContainText(/900 × \d+/);
    await shoot(page, 'obs-d-ocr-compare');
  });

  test('Funnels, Errors, Security and System pages', async ({ page }) => {
    await openObs(page);
    await goto(page, 8);
    await expect(page.getByRole('heading', { name: ui.obs.auth_funnel })).toBeVisible();
    await expect(page.getByText(`${ui.obs.flow}: chequebook`)).toBeVisible();
    await shoot(page, 'obs-d-funnels');
    await goto(page, 9);
    const errors = page.getByRole('table', { name: ui.obs.pages[9] });
    await expect(errors).toBeVisible();
    await shoot(page, 'obs-d-errors');
    await errors.getByRole('link').first().click();
    await expect(page).toHaveURL(/\/observability\/traces\/r-/);
    await goto(page, 10);
    await expect(page.getByRole('article', { name: /authentication/ })).toContainText(ui.obs.pass);
    await expect(page.getByRole('article', { name: /authentication/ })).toContainText(/\d+ turns/);
    await shoot(page, 'obs-d-security');
    await goto(page, 11);
    await expect(page.getByRole('heading', { name: ui.obs.snapshots })).toBeVisible();
    await page.getByRole('combobox', { name: ui.obs.snapshot_pick }).selectOption({ index: 0 });
    await expect(page.getByRole('table', { name: ui.obs.snapshot_changes })).toContainText('retrieval.min_score');
    await shoot(page, 'obs-d-system');
  });

  test('Security shows unavailable when content storage is off', async ({ page }) => {
    await openObs(page);
    await goto(page, 10);
    await page.route('**/api/obs/security*', async route => {
      const response = await route.fetch(); const body = await response.json();
      body.content_available = false;
      for (const check of body.checks) if (['identity_mismatch', 'injection_like_text', 'unmasked_numbers'].includes(check.id)) Object.assign(check, { available: false, count: null, ok: null, trace_ids: [] });
      await route.fulfill({ response, json: body });
    });
    await page.getByRole('button', { name: ui.obs.refresh }).click();
    await expect(page.getByText(ui.obs.content_off)).toBeVisible();
    await expect(page.getByText(ui.obs.unavailable, { exact: true }).first()).toBeVisible();
    await shoot(page, 'obs-d-security-unavailable');
  });

  test('empty and error states for the remaining pages', async ({ page }) => {
    await openObs(page);
    const empties = [
      [6, '**/api/obs/ingestion*', { meta: META, jobs: [], stage_timings: [], failures: [], stuck: [], uploads: { accepted: 0, rejected: 0 } }, ui.obs.no_jobs],
      [7, '**/api/obs/ocr*', { meta: META, ocr: { engine: null, calls: 0, latency_ms: {}, avg_chars: 0, avg_confidence: 0, empty_rate: 0 }, vlm: { calls: 0, errors: 0, latency_ms: {}, tokens_in: 0, tokens_out: 0, usage_share: 0 }, agreement_rate: 0, comparisons: [], text_available: true }, ui.obs.no_ocr],
      [8, '**/api/obs/funnels*', { meta: META, auth: { started: 0, otp_sent: 0, verified: 0, failed: 0, replay_ok: 0 }, flows: {}, escalations: { count: 0, reasons: [] } }, ui.obs.no_funnels],
      [9, '**/api/obs/errors*', EMPTY_LIST, ui.obs.no_errors_title],
      [10, '**/api/obs/security*', { meta: META, content_available: true, checked: { turns: 0, tool_calls: 0 }, checks: [] }, ui.obs.no_data],
      [11, '**/api/obs/system*', { meta: META, snapshots: [], db_latency: { overall: {}, by_collection: [] }, queue: { depth: 0, dropped: 0, failed: 0 }, app: { version: null, retention_days: 30, enabled: true, store_content: true } }, ui.obs.no_data],
    ];
    for (const [index, pattern, body, title] of empties) {
      await goto(page, index);
      // A refresh while the first load is still in flight joins it, so wait until the page has its data before stubbing.
      await expect(page.locator('[aria-busy=true]')).toHaveCount(0);
      await stub(page, pattern, body);
      await page.getByRole('button', { name: ui.obs.refresh }).click();
      await expect(page.getByRole('heading', { name: title })).toBeVisible();
      await shoot(page, `obs-d-empty-${index}`);
      await unstub(page, pattern);
      await stub(page, pattern, {}, 500);
      await page.getByRole('button', { name: ui.obs.refresh }).click();
      await expect(page.getByRole('alert')).toContainText(ui.obs.load_error);
      await unstub(page, pattern);
    }
  });
});

// ---------------------------------------------------------------- b) sessions, trace detail

test.describe('b) sessions and trace detail', () => {
  test('sessions list has search, sort, filter and demo badges; a row opens the session', async ({ page }) => {
    await openObs(page);
    await goto(page, 1);
    const table = page.getByRole('table', { name: ui.obs.pages[1] });
    await expect(table).toBeVisible();
    await expect(page.getByText(ui.obs.demo).first()).toBeVisible();
    await shoot(page, 'obs-b-sessions');
    const rows = await table.locator('tbody tr').count();
    await page.getByLabel(`${ui.obs.filter_by} ${ui.obs.col_auth}`).selectOption('VERIFIED');
    expect(await table.locator('tbody tr').count()).toBeLessThanOrEqual(rows);
    await page.getByRole('textbox', { name: new RegExp(ui.obs.search) }).fill('zzzz-no-such');
    await expect(page.getByText(ui.obs.no_match)).toBeVisible();
    await page.getByRole('textbox', { name: new RegExp(ui.obs.search) }).fill('');
    await table.getByRole('button', { name: ui.obs.col_turns }).click();
    await expect(table.locator('th[aria-sort="ascending"]')).toHaveCount(1);
    await table.locator('tbody tr').first().getByRole('link').click();
    await expect(page.getByText(ui.obs.timeline)).toBeVisible();
    await expect(page.getByRole('link', { name: ui.obs.open_trace }).first()).toBeVisible();
    await shoot(page, 'obs-b-session-detail');
  });

  test('trace detail: summary, waterfall, span side panel, log, tools and raw tabs', async ({ page }) => {
    await openObs(page);
    await goto(page, 2);
    await page.getByLabel(`${ui.obs.filter_by} ${ui.obs.col_path}`).selectOption('llm');
    await page.getByRole('table', { name: ui.obs.pages[2] }).locator('tbody tr').first().getByRole('link').click();
    await expect(page.getByText(ui.obs.steps)).toBeVisible();
    await expect(page.getByText(ui.obs.tool_calls).first()).toBeVisible();
    await page.getByRole('tab', { name: new RegExp(ui.obs.tab_spans) }).click();
    const rows = page.getByRole('list', { name: ui.obs.tab_spans }).getByRole('button');
    expect(await rows.count()).toBeGreaterThan(5);
    await expect(page.getByText(ui.obs.span_select)).toBeVisible();
    await rows.filter({ hasText: 'provider request' }).first().click();
    const panel = page.getByRole('complementary', { name: ui.obs.span_panel });
    await expect(panel.getByText(ui.obs.span_attrs)).toBeVisible();
    await expect(panel).toContainText('tokens_in');
    await shoot(page, 'obs-b-trace-spans');
    await page.getByLabel(ui.obs.span_type).selectOption('tool');
    expect(await rows.count()).toBeLessThan(5);
    await page.getByRole('tab', { name: new RegExp(ui.obs.tab_log) }).click();
    const log = page.getByRole('region', { name: ui.obs.tab_log });
    await expect(log).toContainText('INFO');
    await page.getByLabel(ui.obs.log_filter).fill('tool');
    await expect(page.getByRole('button', { name: ui.obs.copy_all })).toBeVisible();
    await shoot(page, 'obs-b-trace-log');
    await page.getByRole('tab', { name: ui.obs.tab_tools }).click();
    await expect(page.getByText(ui.obs.tools_visible)).toBeVisible();
    await page.getByRole('tab', { name: ui.obs.tab_conversation }).click();
    await expect(page.getByText(ui.assistant_name)).toBeVisible();
    await page.getByRole('tab', { name: ui.obs.tab_raw }).click();
    await expect(page.getByRole('group', { name: ui.obs.tab_raw })).toBeVisible();
  });

  test('an errored trace shows its failed span, error text and reached limits', async ({ page }) => {
    await openObs(page);
    await goto(page, 2);
    await page.getByLabel(`${ui.obs.filter_by} ${ui.obs.col_status}`).selectOption('error');
    await page.getByRole('table', { name: ui.obs.pages[2] }).locator('tbody tr').first().getByRole('link').click();
    await page.getByRole('tab', { name: new RegExp(ui.obs.tab_spans) }).click();
    await page.getByRole('list', { name: ui.obs.tab_spans }).getByRole('button', { name: new RegExp(ui.obs.span_failed) }).first().click();
    await expect(page.getByRole('alert')).toBeVisible();
    await shoot(page, 'obs-b-trace-error');
  });

  test('sessions and traces empty states, and a missing trace', async ({ page }) => {
    await openObs(page);
    await goto(page, 1);
    await stub(page, '**/api/obs/sessions*', EMPTY_LIST);
    await page.getByRole('button', { name: ui.obs.refresh }).click();
    await expect(page.getByRole('heading', { name: ui.obs.no_sessions })).toBeVisible();
    await shoot(page, 'obs-b-sessions-empty');
    await unstub(page, '**/api/obs/sessions*');
    await goto(page, 2);
    await stub(page, '**/api/obs/traces?*', EMPTY_LIST);
    await page.getByRole('button', { name: ui.obs.refresh }).click();
    await expect(page.getByRole('heading', { name: ui.obs.no_data })).toBeVisible();
    await shoot(page, 'obs-b-traces-empty');
  });
});

// ---------------------------------------------------------------- e) explanations: reasons, Why panel, feature health

test.describe('e) explanations', () => {
  test('overview shows decline reasons, partial-upload reasons and Feature health', async ({ page }) => {
    await openObs(page);
    await expect(page.getByRole('heading', { name: ui.obs.decline_reasons_title })).toBeVisible();
    const reasons = page.getByRole('list', { name: ui.obs.decline_reasons_title });
    await expect(reasons.getByRole('link').first()).toBeVisible();
    await expect(page.getByRole('heading', { name: ui.obs.partial_reasons_title })).toBeVisible();
    await expect(page.getByRole('list', { name: ui.obs.partial_reasons_title }).getByRole('link').first()).toBeVisible();
    const health = page.getByRole('table', { name: ui.obs.feature_health });
    await expect(health).toBeVisible();
    await expect(health).toContainText('knowledge');
    await expect(health.getByRole('columnheader', { name: ui.obs.col_avg_in })).toBeVisible();
    await shoot(page, 'obs-e-overview-reasons');
    await reasons.getByRole('link').first().click();
    await expect(page).toHaveURL(/\/observability\/traces\?.*reason=/);
  });

  test('traces list has Outcome and Reasons columns and filters by outcome, intent and reason', async ({ page }) => {
    await openObs(page);
    await goto(page, 2);
    const table = page.getByRole('table', { name: ui.obs.pages[2] });
    await expect(table.getByRole('columnheader', { name: ui.obs.col_outcome })).toBeVisible();
    await expect(table.getByRole('columnheader', { name: ui.obs.col_reasons })).toBeVisible();
    await page.getByLabel(ui.obs.filter_outcome, { exact: true }).selectOption('declined');
    await expect(page).toHaveURL(/outcome=declined/);
    await expect(table.locator('tbody tr').first()).toContainText('declined');
    await page.getByLabel(ui.obs.filter_intent, { exact: true }).selectOption('knowledge');
    await page.getByLabel(ui.obs.filter_reason, { exact: true }).selectOption('no_match');
    await expect(page).toHaveURL(/reason=no_match/);
    await expect(table.locator('tbody tr').first()).toContainText('no_match');
    await shoot(page, 'obs-e-traces');
  });

  test('a declined trace explains why, links the reason to its span and marks the waterfall', async ({ page }) => {
    await openObs(page);
    await goto(page, 2);
    await page.getByLabel(ui.obs.filter_reason, { exact: true }).selectOption('no_match');
    await page.getByRole('table', { name: ui.obs.pages[2] }).locator('tbody tr').first().getByRole('link').click();
    const why = page.getByTestId('why');
    await expect(why).toContainText('no_match');
    await expect(why).toContainText('Nothing in the bank');
    await why.getByRole('button', { name: new RegExp(ui.obs.why_open_span) }).first().click();
    await expect(page.getByRole('complementary', { name: ui.obs.span_panel })).toContainText('no_good_match');
    await expect(page.locator('[data-marker="decline"]').first()).toBeVisible();
    // Key events (on by default) hide database and quota spans; "show all spans" brings them back.
    const rows = page.getByRole('list', { name: ui.obs.tab_spans }).getByRole('button');
    await expect(page.getByLabel(ui.obs.key_events)).toBeChecked();
    const key = await rows.count();
    // The switches are controlled by the URL, so click and wait for the state instead of asserting at once.
    await page.getByLabel(ui.obs.show_all_spans).click();
    await expect(page.getByLabel(ui.obs.show_all_spans)).toBeChecked();
    await expect.poll(() => rows.count()).toBeGreaterThan(key);
    await page.getByLabel(ui.obs.key_events).click();
    await expect(page.getByLabel(ui.obs.key_events)).toBeChecked();
    await expect.poll(() => rows.count()).toBe(key);
    await shoot(page, 'obs-e-trace-why');
  });

  test('a fallback trace marks the 429, the cooldown and the fallback in the waterfall', async ({ page }) => {
    await openObs(page);
    await goto(page, 2);
    await page.getByLabel(ui.obs.filter_reason, { exact: true }).selectOption('model_fallback');
    await page.getByRole('table', { name: ui.obs.pages[2] }).locator('tbody tr').first().getByRole('link').click();
    await expect(page.getByTestId('why')).toContainText('rate_limited');
    for (const kind of ['429', 'cooldown', 'fallback']) await expect(page.locator(`[data-marker="${kind}"]`).first()).toBeVisible();
    await shoot(page, 'obs-e-trace-fallback');
  });

  test('a number-check failure marks the verify span with the failing numbers', async ({ page }) => {
    await openObs(page);
    await goto(page, 2);
    await page.getByLabel(ui.obs.filter_reason, { exact: true }).selectOption('number_check_failed');
    await page.getByRole('table', { name: ui.obs.pages[2] }).locator('tbody tr').first().getByRole('link').click();
    await expect(page.locator('[data-marker="number_check"]').first()).toContainText('99.9');
  });

  test('LLM page shows failure causes, the cooldown timeline, token components and tokens by path', async ({ page }) => {
    await openObs(page);
    await goto(page, 3);
    await expect(page.getByRole('heading', { name: ui.obs.error_causes_title })).toBeVisible();
    await expect(page.getByText(/Rate limited/).first()).toBeVisible();
    await expect(page.getByRole('list', { name: ui.obs.cooldown_title })).toBeVisible();
    await expect(page.getByRole('heading', { name: ui.obs.components_title })).toBeVisible();
    await expect(page.locator('.recharts-bar-rectangle').first()).toBeVisible();
    const paths = page.getByRole('list', { name: ui.obs.path_tokens_title });
    for (const key of ['path_code_only', 'path_knowledge', 'path_agent', 'path_upload']) await expect(paths).toContainText(ui.obs[key]);
    await shoot(page, 'obs-e-llm');
  });

  test('Ingestion page lists partial files with their reasons and a retry marker', async ({ page }) => {
    await openObs(page);
    await goto(page, 6);
    const table = page.getByRole('table', { name: ui.obs.partial_files_title });
    await expect(table).toBeVisible();
    await expect(table).toContainText(ui.obs.retryable);
    await expect(table).toContainText(ui.obs.not_retryable);
    await shoot(page, 'obs-e-ingestion');
  });
});
