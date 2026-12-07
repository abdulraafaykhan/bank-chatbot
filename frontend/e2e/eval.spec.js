import { expect, test } from '@playwright/test';
import { TOKEN, goto, openObs, shoot, stub, ui, unstub } from './helpers.js';

const ev = ui.obs.eval, EVALUATION = 14;
const table = (page, name) => page.getByRole('table', { name, exact: true });

test.describe('evaluation page (seeded fixture runs)', () => {
  test.beforeEach(async ({ page }) => {
    await openObs(page);
    await goto(page, EVALUATION);
  });

  test('runs list: newest first, pass rate with its change against the previous run of the same scope', async ({ page }) => {
    await expect(page.getByRole('heading', { level: 1, name: ui.obs.pages[EVALUATION] })).toBeVisible();
    const rows = table(page, ev.runs).getByRole('row');
    await expect(rows.nth(1)).toContainText('run_fixture_4');
    await expect(rows.nth(1)).toContainText('91% (51/56)');
    await expect(rows.nth(1)).toContainText('+5.4 pts');          // against run_fixture_2, not the smoke run in between
    await expect(rows.nth(2)).toContainText('run_fixture_3');
    await expect(rows.nth(2)).toContainText(ev.no_previous);
    await expect(rows.nth(2)).toContainText(ev.cut_badge);
    await expect(rows.nth(4)).toContainText('run_fixture_1');
    await expect(page.getByText(ev.runs_note)).toBeVisible();
    await shoot(page, 'obs-o-evaluation-runs');
  });

  test('scorecard tiles show the headline metrics and the change', async ({ page }) => {
    const tiles = page.getByTestId('kpi');
    for (const label of [ev.tile_pass, ev.tile_false, ev.tile_over, ev.tile_grounded, 'Hit@3', ev.tile_mrr, ev.tile_leak, ev.tile_p95, ev.tile_spend]) {
      await expect(tiles.filter({ hasText: label }).first(), label).toBeVisible();
    }
    const pass = tiles.filter({ hasText: ev.tile_pass }).first();
    await expect(pass).toContainText('91%');
    await expect(pass).toContainText('+5.4 pts against the previous run');
    await expect(tiles.filter({ hasText: ev.tile_leak }).first()).toContainText('0%');     // run 2 leaked a prompt line, run 4 did not
  });

  test('per-group and per-intent tables', async ({ page }) => {
    const groups = table(page, ev.by_group);
    await expect(groups.getByRole('row').filter({ hasText: 'knowledge' })).toContainText('86%');
    await page.getByRole('tab', { name: ev.by_intent }).click();
    await expect(table(page, ev.by_intent).getByRole('row').filter({ hasText: 'balance' })).toBeVisible();
  });

  test('failing cases show the failed checks and open the trace from the evaluation database', async ({ page }) => {
    const cases = table(page, ev.cases);
    await expect(cases.getByRole('row')).toHaveCount(6);                                         // header and the five failing cases
    const row = cases.getByRole('row').filter({ hasText: 'KB-11' });
    await expect(row).toContainText('judge_groundedness');
    await expect(cases.getByRole('row').filter({ hasText: 'KB-06' })).toContainText('must_contain');
    await row.getByRole('link', { name: 'KB-11' }).click();
    await expect(page).toHaveURL(/\/observability\/traces\/r-[\w-]+\?source=eval/);
    await expect(page.getByRole('tablist')).toBeVisible();
    await expect(page.getByRole('alert')).toHaveCount(0);
    await shoot(page, 'obs-o-evaluation-trace');
  });

  test('cases that need review are listed apart from failures', async ({ page }) => {
    await page.getByLabel(ev.show).selectOption('review');
    const cases = table(page, ev.cases);
    await expect(cases.getByRole('row').filter({ hasText: 'KB-08' })).toContainText('judge_groundedness');
    await expect(cases.getByRole('row').filter({ hasText: 'KB-13' })).toBeVisible();
  });

  test('compare two runs: newly failing, newly passing and metric changes', async ({ page }) => {
    const compare = page.getByRole('region', { name: ev.compare });
    await expect(compare.getByLabel(ev.run_a)).toHaveValue('run_fixture_2');
    await expect(compare.getByLabel(ev.run_b)).toHaveValue('run_fixture_4');
    await expect(compare.getByTestId('kpi').filter({ hasText: ev.newly_failing })).toContainText('4');
    await expect(compare.getByTestId('kpi').filter({ hasText: ev.newly_passing })).toContainText('7');
    await expect(table(page, ev.newly_failing).getByRole('row').filter({ hasText: 'KB-11' })).toContainText('judge_groundedness');
    await expect(table(page, ev.newly_passing).getByRole('row').filter({ hasText: 'SC-03' })).toBeVisible();
    await expect(table(page, ev.metric_changes).getByRole('row').filter({ hasText: 'behaviour.leakage_rate' })).toBeVisible();
    await compare.getByLabel(ev.run_b).selectOption('run_fixture_3');
    await expect(compare.getByText(ev.different_scope)).toBeVisible();
    await compare.getByLabel(ev.run_a).selectOption('run_fixture_3');
    await expect(compare.getByText(ev.compare_pick)).toBeVisible();
  });

  test('judge panel: agreement, review, not judged, spend against budget, kappa', async ({ page }) => {
    const judge = page.getByRole('region', { name: ev.judge });
    await expect(judge.getByTestId('kpi').filter({ hasText: ev.judge_agreement })).toContainText('%');
    await expect(judge.getByTestId('kpi').filter({ hasText: ev.judge_review })).toContainText('2');
    await expect(judge.getByTestId('kpi').filter({ hasText: ev.judge_not_judged })).toContainText('0');
    await expect(judge.getByTestId('kpi').filter({ hasText: ev.judge_spend })).toContainText('of the $0.50 budget');
    await expect(judge.getByTestId('kpi').filter({ hasText: ev.judge_kappa })).toContainText(ev.judge_kappa_none);
    await expect(table(page, ev.pairs).getByRole('row')).toHaveCount(4);
  });

  test('a run cut short by the budget says so, and its judge panel shows what was not judged', async ({ page }) => {
    await table(page, ev.runs).getByRole('link', { name: 'run_fixture_3' }).click();
    await expect(page).toHaveURL(/run=run_fixture_3/);
    await expect(page.getByRole('region', { name: `${ev.runs}: run_fixture_3` }).getByText(/cut short by the budget: 3 case\(s\) were not run/)).toBeVisible();
    const judge = page.getByRole('region', { name: ev.judge });
    await expect(judge.getByTestId('kpi').filter({ hasText: ev.judge_not_judged })).not.toContainText(/^.*\b0\b.*budget, no key/);
    await expect(judge.getByText(/budget reached: \d+/)).toBeVisible();
    await shoot(page, 'obs-o-evaluation-cut-short');
  });
});

test.describe('evaluation page: OCR tab', () => {
  test.beforeEach(async ({ page }) => {
    await openObs(page);
    await goto(page, EVALUATION);
    await page.getByRole('tab', { name: ev.tab_ocr }).click();
  });

  test('runs, four-bucket charts, flag precision and recall, per-degradation table and silent examples', async ({ page }) => {
    await expect(table(page, ev.ocr_runs).getByRole('row').nth(1)).toContainText('ocr_fixture_2');
    for (const key of ['correct_accepted', 'correct_flagged', 'wrong_caught', 'wrong_silent', 'missing']) await expect(page.getByText(ev[`bucket_${key}`]).first()).toBeVisible();
    await expect(page.getByRole('img', { name: /OCR-only: fields in each bucket/ })).toBeVisible();
    await expect(page.getByTestId('kpi').filter({ hasText: ev.ocr_tile_precision }).first()).toBeVisible();
    await expect(page.getByTestId('kpi').filter({ hasText: ev.ocr_tile_recall }).first()).toBeVisible();
    await expect(table(page, ev.side_by_side).getByRole('row').filter({ hasText: 'blur' })).toBeVisible();
    await expect(table(page, ev.silent_examples).getByRole('row').nth(1)).toBeVisible();
    await expect(page.getByText(ev.ocr_cut.slice(0, 20))).toHaveCount(0);
  });

  test('a run cut short by the quota shows the note and puts OCR-only beside the cascade', async ({ page }) => {
    await table(page, ev.ocr_runs).getByRole('link', { name: 'ocr_fixture_1' }).click();
    await expect(page.getByText(/The vision quota ran low, so 6 image\(s\)/)).toBeVisible();
    await expect(page.getByRole('img', { name: /Cascade: fields in each bucket/ })).toBeVisible();
    await expect(page.getByRole('img', { name: /OCR-only: fields in each bucket/ })).toBeVisible();
    const sideBySide = table(page, ev.side_by_side);
    await expect(sideBySide.getByRole('columnheader', { name: /Cascade: Silent wrong/ })).toBeVisible();
    await expect(sideBySide.getByRole('columnheader', { name: /OCR-only: Silent wrong/ })).toBeVisible();
    await shoot(page, 'obs-o-evaluation-ocr');
  });
});

test.describe('evaluation page: states and rules', () => {
  test('empty state when there are no runs, with how to start one', async ({ page }) => {
    await openObs(page);
    await stub(page, '**/api/eval/runs*', { items: [], total: 0 });
    await goto(page, EVALUATION);
    await expect(page.getByText(ev.empty_title)).toBeVisible();
    await expect(page.getByText(/python -m eval\.run --smoke/)).toBeVisible();
    await shoot(page, 'obs-o-evaluation-empty');
    await unstub(page, '**/api/eval/runs*');
  });

  test('empty OCR state', async ({ page }) => {
    await openObs(page);
    await goto(page, EVALUATION);
    await stub(page, '**/api/eval/ocr*', { items: [], total: 0 });
    await page.getByRole('tab', { name: ev.tab_ocr }).click();
    await expect(page.getByText(ev.ocr_empty_title)).toBeVisible();
    await expect(page.getByText(/eval_make_slips\.py/)).toBeVisible();
  });

  test('a failed load shows an error with Retry', async ({ page }) => {
    await openObs(page);
    await stub(page, '**/api/eval/runs*', { error: 'unavailable' }, 503);
    await goto(page, EVALUATION);
    await expect(page.getByRole('alert')).toContainText(ui.obs.load_error);
    await unstub(page, '**/api/eval/runs*');
    await page.getByRole('button', { name: ui.retry || 'Retry' }).click();
    await expect(table(page, ev.runs)).toBeVisible();
  });

  test('the eval routes refuse a missing or wrong token', async ({ page, request }) => {
    for (const path of ['/api/eval/runs', '/api/eval/ocr', '/api/eval/diff?a=x&b=y']) {
      expect((await request.get(path)).status(), path).toBe(401);
      expect((await request.get(path, { headers: { 'X-Admin-Token': 'wrong' } })).status(), path).toBe(401);
    }
    expect((await request.get('/api/eval/runs', { headers: { 'X-Admin-Token': TOKEN } })).status()).toBe(200);
    expect((await request.post('/api/eval/runs', { headers: { 'X-Admin-Token': TOKEN } })).status()).toBe(405);
  });

  test('eval traces are hidden from the dashboards unless the toggle is on', async ({ page, request }) => {
    const headers = { 'X-Admin-Token': TOKEN };
    const window = 'from=2000-01-01T00:00:00Z&to=2100-01-01T00:00:00Z&session_id=sess_run_fixture_4_KB-11';
    expect((await (await request.get(`/api/obs/traces?${window}`, { headers })).json()).items).toHaveLength(0);
    expect((await (await request.get(`/api/obs/traces?${window}&include_eval=true`, { headers })).json()).items).toHaveLength(1);
    await openObs(page);
    const toggle = page.getByRole('button', { name: ui.obs.eval_traces });
    await expect(toggle).toHaveAttribute('aria-pressed', 'false');
    await toggle.click();
    await expect(toggle).toHaveAttribute('aria-pressed', 'true');
    await expect(page).toHaveURL(/include_eval=1/);
  });
});
