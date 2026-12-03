import { readFileSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { expect, test } from '@playwright/test';

const ui = JSON.parse(readFileSync(new URL('../../config/ui.json', import.meta.url)));
const SHOTS = fileURLToPath(new URL('../../data/screenshots/', import.meta.url));
mkdirSync(SHOTS, { recursive: true });
const TOKEN = 'fixture-token';

async function shoot(page, name) {
  for (const [label, width, height] of [['360', 360, 800], ['1280', 1280, 900]]) {
    await page.setViewportSize({ width, height });
    for (const theme of ['light', 'dark']) {
      await page.evaluate(value => { document.documentElement.dataset.theme = value; }, theme);
      await page.waitForTimeout(250);
      const scroll = await page.evaluate(() => ({ page: document.documentElement.scrollWidth, width: innerWidth }));
      expect(scroll.page, `${name} overflows at ${label}px (${theme})`).toBeLessThanOrEqual(scroll.width);
      await page.screenshot({ path: `${SHOTS}${name}-${label}-${theme}.png`, fullPage: true });
    }
  }
}

test('token gate rejects a wrong token and keeps the right one in memory only', async ({ page }) => {
  await page.goto('/observability');
  await expect(page.getByRole('heading', { name: ui.obs.token_title })).toBeVisible();
  await shoot(page, 'obs-token-gate');
  await page.getByLabel(ui.obs.token_label).fill('wrong');
  await page.getByRole('button', { name: ui.obs.token_submit }).click();
  await expect(page.getByRole('alert')).toContainText(ui.obs.token_bad);
  await page.getByLabel(ui.obs.token_label).fill(TOKEN);
  await page.getByRole('button', { name: ui.obs.token_submit }).click();
  await expect(page.getByRole('heading', { name: ui.obs.pages[0] })).toBeVisible();
  const stored = await page.evaluate(() => JSON.stringify([localStorage, sessionStorage]) + document.cookie);
  expect(stored).not.toContain(TOKEN);
  await page.reload();
  await expect(page.getByRole('heading', { name: ui.obs.token_title })).toBeVisible();
});

test('overview shows KPIs, charts and tables for the seeded range, and unbuilt pages say so', async ({ page }) => {
  await page.goto('/observability');
  await page.getByLabel(ui.obs.token_label).fill(TOKEN);
  await page.getByRole('button', { name: ui.obs.token_submit }).click();
  await page.getByLabel(ui.obs.range).selectOption('7d');
  await expect(page.getByTestId('kpi')).toHaveCount(9);
  await expect(page.getByRole('heading', { name: ui.obs.latency_title })).toBeVisible();
  await expect(page.locator('.recharts-line').first()).toBeVisible();
  await expect(page.getByRole('table', { name: ui.obs.slowest })).toBeVisible();
  await shoot(page, 'obs-overview');
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.getByRole('link', { name: ui.obs.pages[1] }).click();
  await expect(page.getByText(ui.obs.soon)).toBeVisible();
  await shoot(page, 'obs-placeholder');
});

test('empty range shows the empty state', async ({ page }) => {
  await page.goto('/observability');
  await page.getByLabel(ui.obs.token_label).fill(TOKEN);
  await page.getByRole('button', { name: ui.obs.token_submit }).click();
  await page.route('**/api/obs/overview*', route => route.fulfill({ json: { meta: {}, kpis: { turns: 0 }, series: [], sparklines: {}, model_share: [], warnings: [], recent_errors: [], slowest_turns: [] } }));
  await page.getByLabel(ui.obs.range).selectOption('1h');
  await expect(page.getByRole('heading', { name: ui.obs.no_data })).toBeVisible();
  await page.unroute('**/api/obs/overview*');
  await page.route('**/api/obs/overview*', route => route.fulfill({ status: 500, json: {} }));
  await page.getByLabel(ui.obs.range).selectOption('6h');
  await expect(page.getByRole('alert')).toContainText(ui.obs.load_error);
  await shoot(page, 'obs-error');
});
