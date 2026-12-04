import { expect, test } from '@playwright/test';
import { goto, shoot, ui } from './helpers.js';

// One real conversation: sign in, balance, a cheque book request, an upload with a question; then find it in the dashboard.
const TOKEN = process.env.OBS_TOKEN;
test.skip(!TOKEN, 'Set OBS_TOKEN to run the real conversation');

test('a real conversation appears in the dashboard with waterfall, log and flow', async ({ page, context }) => {
  const composer = () => page.getByRole('textbox', { name: ui.placeholder });
  const replies = () => page.getByTestId('assistant-message');
  async function say(text) {
    const before = await replies().count();
    await composer().fill(text);
    await page.getByRole('button', { name: ui.send, exact: true }).click();
    await expect(replies()).toHaveCount(before + 1);
  }

  // ---- the conversation
  await page.goto('/');
  await expect(composer()).toBeEnabled();
  await say('Show my balance. Mobile 9000000001, account 000000000001.');
  await expect(page.getByText(ui.otp_note, { exact: true })).toBeVisible();
  await say('123456');
  await expect(page.getByText('Verified · ****0001')).toBeVisible();
  await expect(replies().last()).toContainText('57,600.00');
  await say('I need a new chequebook');
  for (const option of ['40 pages', 'Emergency (within 1 week)', 'Address on file']) await page.getByRole('button', { name: option, exact: true }).click();
  await page.getByRole('button', { name: 'Confirm', exact: true }).click();
  await expect(page.getByText(/Your cheque book request is submitted/)).toBeVisible();
  await page.locator('input[type=file]').setInputFiles({ name: 'obs-check-note.txt', mimeType: 'text/plain', buffer: Buffer.from('Fictional Harbourline test note. The reference phrase is silver lighthouse. Nothing here is real customer data.') });
  await expect(page.getByTestId('attachment').last()).toContainText(/Ready|Partial/);
  await say('What is the reference phrase in my attached file?');
  await expect(replies().last()).toContainText(/silver lighthouse/i);
  await shoot(page, 'real-chat');
  const session = (await context.cookies()).find(cookie => cookie.name === ui.cookie_name).value;
  await page.waitForTimeout(3000);

  // ---- the dashboard (token entered once, kept in memory)
  await page.goto('/observability?range=1h');
  await page.getByLabel(ui.obs.token_label).fill(TOKEN);
  await page.getByRole('button', { name: ui.obs.token_submit }).click();
  await expect(page.getByRole('heading', { level: 1, name: ui.obs.pages[0] })).toBeVisible();
  await goto(page, 1);
  const row = page.getByRole('table', { name: ui.obs.pages[1] }).locator('tbody tr').filter({ hasText: session.slice(0, 10) });
  await expect(row).toHaveCount(1);
  await expect(row.getByText(ui.obs.demo)).toHaveCount(0);
  await shoot(page, 'real-sessions');
  await row.getByRole('link').click();
  await expect(page.getByText(ui.obs.timeline)).toBeVisible();
  const turns = page.locator('li', { hasText: ui.obs.open_trace });
  expect(await turns.count()).toBeGreaterThanOrEqual(8);
  await expect(page.getByText('AWAITING_OTP')).toBeVisible();
  await expect(page.getByText('VERIFIED').first()).toBeVisible();
  await expect(page.getByText(/chequebook: .*done/)).toBeVisible();
  await expect(page.getByText(ui.obs.demo)).toHaveCount(0);
  await shoot(page, 'real-session-detail');

  // the balance turn: tool call, waterfall, log
  await turns.filter({ hasText: 'Show my balance' }).last().getByRole('link', { name: ui.obs.open_trace }).click();
  await page.getByRole('tab', { name: new RegExp(ui.obs.tab_spans) }).click();
  const rows = page.getByRole('list', { name: ui.obs.tab_spans }).getByRole('button');
  expect(await rows.count()).toBeGreaterThan(8);
  await expect(rows.filter({ hasText: 'get_balance' }).first()).toBeVisible();
  await rows.filter({ hasText: 'provider request' }).first().click();
  await expect(page.getByRole('complementary', { name: ui.obs.span_panel })).toContainText('tokens_in');
  await shoot(page, 'real-trace-spans');
  await page.getByRole('tab', { name: new RegExp(ui.obs.tab_log) }).click();
  await expect(page.getByRole('region', { name: ui.obs.tab_log })).toContainText('TOOL');
  await shoot(page, 'real-trace-log');
  await page.getByRole('tab', { name: ui.obs.tab_tools }).click();
  await expect(page.getByText('get_balance').first()).toBeVisible();
  await expect(page.getByText(ui.obs.demo)).toHaveCount(0);

  // the cheque book confirmation, then the upload job
  await page.goBack(); await page.goBack();
  await expect(page.getByText(ui.obs.timeline)).toBeVisible();
  await page.locator('li', { hasText: 'Confirm' }).filter({ hasText: ui.obs.open_trace }).first().getByRole('link', { name: ui.obs.open_trace }).click();
  await expect(page.getByText(/chequebook: .*done/)).toBeVisible();
  await goto(page, 6);
  await expect(page.getByRole('table', { name: ui.obs.jobs_table }).getByText('obs-check-note.txt')).toBeVisible();
  await shoot(page, 'real-ingestion');
  await page.getByRole('button', { name: /\d+ stages/ }).first().click();
  await expect(page.getByRole('dialog').getByText(ui.obs.stage_timeline).first()).toBeVisible();
  await shoot(page, 'real-ingestion-stages');
});
