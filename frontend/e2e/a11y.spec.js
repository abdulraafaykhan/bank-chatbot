import AxeBuilder from '@axe-core/playwright';
import { expect, test } from '@playwright/test';
import { goto, openObs, ui } from './helpers.js';

// Dev-only accessibility check (axe-core, WCAG 2.x A and AA rules). Serious and critical findings fail the test.
async function audit(page, name) {
  for (const theme of ['light', 'dark']) {
    await page.evaluate(value => { document.documentElement.dataset.theme = value; }, theme);
    await page.waitForTimeout(250);
    const { violations } = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']).analyze();
    const bad = violations.filter(item => ['serious', 'critical'].includes(item.impact));
    expect(bad.map(item => `${item.id} (${item.impact}): ${item.nodes.slice(0, 3).map(node => node.target.join(' ')).join(' | ')}`), `${name} (${theme})`).toEqual([]);
  }
}

test('chat: empty state and a conversation', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByRole('heading', { name: ui.empty_title })).toBeVisible();
  await audit(page, 'chat empty');
  await page.getByRole('textbox', { name: ui.placeholder }).fill('hi');
  await page.getByRole('button', { name: ui.send, exact: true }).click();
  await expect(page.getByTestId('assistant-message')).toBeVisible();
  await audit(page, 'chat conversation');
});

test('observability: token gate and every page', async ({ page }) => {
  await page.goto('/observability');
  await audit(page, 'token gate');
  await openObs(page);
  await audit(page, 'overview');
  for (const [index, name] of [[1, 'sessions'], [2, 'traces'], [3, 'llm'], [4, 'tools'], [5, 'rag'], [6, 'ingestion'], [7, 'ocr'], [8, 'funnels'], [9, 'errors'], [10, 'security'], [11, 'system'], [12, 'documents'], [13, 'retrieved'], [14, 'evaluation']]) {
    await goto(page, index);
    await expect(page.getByRole('heading', { level: 1, name: ui.obs.pages[index] })).toBeVisible();
    await page.waitForTimeout(600);
    await audit(page, name);
  }
});

test('observability: details, tabs and panels', async ({ page }) => {
  await openObs(page);
  await goto(page, 1);
  await page.getByRole('table', { name: ui.obs.pages[1] }).locator('tbody tr').first().getByRole('link').click();
  await expect(page.getByText(ui.obs.timeline)).toBeVisible();
  await audit(page, 'session detail');
  await page.getByRole('link', { name: ui.obs.open_trace }).first().click();
  await page.getByRole('tab', { name: new RegExp(ui.obs.tab_spans) }).click();
  await page.getByRole('list', { name: ui.obs.tab_spans }).getByRole('button').last().click();
  await audit(page, 'trace spans with panel');
  for (const tab of [ui.obs.tab_log, ui.obs.tab_tools, ui.obs.tab_conversation, ui.obs.tab_raw]) {
    await page.getByRole('tab', { name: new RegExp(tab) }).click();
    await audit(page, `trace ${tab}`);
  }
  await goto(page, 5);
  await page.getByRole('button', { name: ui.obs.show_passages }).first().click();
  await audit(page, 'rag passages drawer');
  await page.keyboard.press('Escape');
  await goto(page, 7);
  await page.getByRole('button', { name: ui.obs.show_texts }).first().click();
  await audit(page, 'ocr compare drawer');
});

test('observability: evaluation page, its tabs, a compare and a cut-short run', async ({ page }) => {
  await openObs(page);
  await goto(page, 14);
  await expect(page.getByRole('heading', { level: 1, name: ui.obs.pages[14] })).toBeVisible();
  await audit(page, 'evaluation runs');
  await page.getByRole('region', { name: ui.obs.eval.compare }).getByLabel(ui.obs.eval.run_b).selectOption('run_fixture_3');
  await audit(page, 'evaluation compare, different scope');
  await page.getByRole('link', { name: 'run_fixture_3' }).click();
  await expect(page.getByText(/cut short by the budget/)).toBeVisible();
  await audit(page, 'evaluation cut short');
  await page.getByRole('tab', { name: ui.obs.eval.tab_ocr }).click();
  await expect(page.getByRole('img', { name: /OCR-only: fields in each bucket/ })).toBeVisible();
  await audit(page, 'evaluation OCR');
  await page.getByRole('link', { name: 'ocr_fixture_1' }).click();
  await expect(page.getByText(/vision quota ran low/)).toBeVisible();
  await audit(page, 'evaluation OCR cut short');
});