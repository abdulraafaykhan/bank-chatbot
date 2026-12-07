import { readFileSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { expect } from '@playwright/test';

export const ui = JSON.parse(readFileSync(new URL('../../config/ui.json', import.meta.url)));
export const SHOTS = fileURLToPath(new URL('../../data/screenshots/', import.meta.url));
export const TOKEN = process.env.OBS_TOKEN || 'fixture-token';
mkdirSync(SHOTS, { recursive: true });

/** Open the dashboard (a 7 day range covers all seeded data) and pass the token gate. The token is memory only, so tests navigate by clicking. */
export async function openObs(page, query = '?range=7d', token = TOKEN) {
  await page.goto(`/observability${query}`);
  await page.getByLabel(ui.obs.token_label).fill(token);
  await page.getByRole('button', { name: ui.obs.token_submit }).click();
  await expect(page.getByRole('heading', { level: 1, name: ui.obs.pages[0] })).toBeVisible();
  // A refresh while the first load is still in flight joins that load, so let it finish before a test stubs an endpoint.
  await page.waitForLoadState('networkidle');
}

export async function goto(page, index) {
  await page.getByRole('navigation', { name: ui.obs.sidebar }).getByRole('link', { name: ui.obs.pages[index], exact: true }).click();
  await page.waitForLoadState('networkidle');
  // networkidle is already reached when the page was loaded once, so wait for the skeleton to go; a refresh that stubs an endpoint must not join the first load.
  await expect(page.locator('[aria-busy=true]')).toHaveCount(0);
}

/** Screenshot the current screen at 360px and 1280px in light and dark; fail on horizontal page overflow. */
export async function shoot(page, name) {
  for (const [label, width, height] of [['360', 360, 800], ['1280', 1280, 900]]) {
    await page.setViewportSize({ width, height });
    for (const theme of ['light', 'dark']) {
      await page.evaluate(value => { document.documentElement.dataset.theme = value; }, theme);
      await page.waitForTimeout(200);
      const scroll = await page.evaluate(() => ({ page: document.documentElement.scrollWidth, width: innerWidth }));
      expect(scroll.page, `${name} overflows horizontally at ${label}px (${theme})`).toBeLessThanOrEqual(scroll.width);
      await page.screenshot({ path: `${SHOTS}${name}-${label}-${theme}.png`, fullPage: true });
    }
  }
  await page.setViewportSize({ width: 1280, height: 900 });
}

/** Make an endpoint answer with a fixed body, for empty and error states. */
export const stub = (page, pattern, body, status = 200) => page.route(pattern, route => route.fulfill({ status, json: body }));
export const unstub = (page, pattern) => page.unroute(pattern);
