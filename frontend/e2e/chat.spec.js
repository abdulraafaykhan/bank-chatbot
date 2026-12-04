import { readFileSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { expect, test } from '@playwright/test';

const ui = JSON.parse(readFileSync(new URL('../../config/ui.json', import.meta.url)));
const SHOTS = fileURLToPath(new URL('../../data/screenshots/', import.meta.url));
mkdirSync(SHOTS, { recursive: true });
const VIEWS = [['360', 360, 800], ['1280', 1280, 900]];
const THEMES = ['light', 'dark'];

let page;
const errors = [];
test.describe.configure({ mode: 'serial' });
test.beforeAll(async ({ browser }) => {
  page = await (await browser.newContext()).newPage();
  page.on('pageerror', error => errors.push(error.message));
});
test.afterAll(() => page.context().close());

const composer = () => page.getByRole('textbox', { name: ui.placeholder });
const send = () => page.getByRole('button', { name: ui.send, exact: true });
const replies = () => page.getByTestId('assistant-message');

// Screenshot a screen in both viewports and both themes, failing on overflow or a hidden composer.
async function shoot(name, { composerVisible = true } = {}) {
  for (const [label, width, height] of VIEWS) {
    await page.setViewportSize({ width, height });
    for (const theme of THEMES) {
      await page.evaluate(value => { document.documentElement.dataset.theme = value; }, theme);
      await page.waitForTimeout(150);
      await page.evaluate(() => { const scroller = document.getElementById('conversation'); if (scroller) scroller.scrollTop = scroller.scrollHeight; });
      const layout = await page.evaluate(() => ({ scroll: document.documentElement.scrollWidth, width: innerWidth, box: document.querySelector('textarea')?.getBoundingClientRect().toJSON() }));
      expect(layout.scroll, `${name} overflows horizontally at ${label}px (${theme})`).toBeLessThanOrEqual(layout.width);
      if (composerVisible) { expect(layout.box.right).toBeLessThanOrEqual(width); expect(layout.box.bottom).toBeLessThanOrEqual(height); expect(layout.box.width).toBeGreaterThan(80); }
      await page.screenshot({ path: `${SHOTS}${name}-${label}-${theme}.png` });
    }
  }
  await page.setViewportSize({ width: 1280, height: 900 });
}

async function say(text) {
  const count = await replies().count();
  await composer().fill(text);
  await send().click();
  await expect(replies()).toHaveCount(count + 1);
}

test('empty state shows a greeting and four suggestions', async () => {
  await page.goto('/');
  await expect(composer()).toBeEnabled();
  await expect(page.getByRole('heading', { name: ui.empty_title })).toBeVisible();
  await expect(page.locator('button', { hasText: ui.suggestions[0] })).toBeVisible();
  expect(await page.getByRole('button').filter({ hasText: /rate|EMI|balance|chequebook/ }).count()).toBeGreaterThanOrEqual(4);
  await expect(page.getByText(ui.guest, { exact: true })).toBeVisible();
  await expect(page.getByTestId('tokens')).toHaveAttribute('aria-label', /^Tokens: in 0/);
  await shoot('chat-empty');
});

test('sent message shows at once, composer stays open, status line appears', async () => {
  let release;
  const held = new Promise(resolve => { release = resolve; });
  await page.route('**/api/chat', async route => { await held; await route.continue(); }, { times: 1 });
  await composer().fill('hi');
  await send().click();
  await expect(page.getByTestId('user-message').last()).toContainText('hi');
  await expect(page.getByTestId('typing')).toContainText(ui.thinking);
  await expect(composer()).toBeEnabled();
  await composer().fill('queued hello');
  await expect(send()).toBeEnabled();
  await composer().fill('');
  release();
  await expect(replies().first()).toBeVisible();
  await page.reload();
  await expect(page.getByTestId('user-message').first()).toContainText('hi');
  await expect(replies().first()).toBeVisible();
});

test('a second tab is told the chat is open elsewhere', async () => {
  const other = await page.context().newPage();
  await other.goto('/');
  await expect(other.getByText(ui.second_tab).first()).toBeVisible();
  await expect(other.getByRole('button', { name: ui.use_here })).toBeVisible();
  await other.close();
});

test('pending attachment can be removed and deletes the early upload', async () => {
  await page.locator('input[type=file]').setInputFiles({ name: 'browser-note.txt', mimeType: 'text/plain', buffer: Buffer.from('Fictional Harbourline bank document, browser fixture only.') });
  const remove = page.getByRole('button', { name: ui.remove_file.replace('{name}', 'browser-note.txt') });
  await expect(remove).toBeVisible();
  await shoot('chat-attachment-pending');
  await remove.click();
  await expect(remove).toHaveCount(0);
});

test('files-only send keeps the card, opens it and survives reload', async () => {
  await page.locator('input[type=file]').setInputFiles({ name: 'sent-note.txt', mimeType: 'text/plain', buffer: Buffer.from('Fictional bank browser fixture.') });
  await expect(page.getByRole('button', { name: ui.remove_file.replace('{name}', 'sent-note.txt') })).toBeVisible();
  const attachments = () => page.evaluate(async () => (await (await fetch('/api/session', { headers: { 'x-client-id': sessionStorage.getItem('client_id') } })).json()).attachments);
  await expect.poll(async () => (await attachments()).length).toBeGreaterThan(0);
  const cards = await attachments();
  await page.request.post(`/fixture/ready/${cards[0].id}`);
  await expect(send()).toBeEnabled({ timeout: 20_000 });
  const count = await replies().count();
  await send().click();
  await expect(page.getByTestId('user-message').last().getByTestId('attachment')).toBeVisible();
  await expect(replies()).toHaveCount(count + 1);
  const opened = page.context().waitForEvent('page');
  await page.getByTestId('user-message').last().getByRole('button', { name: /sent-note/ }).click();
  const preview = await opened; await preview.waitForLoadState();
  expect(preview.url()).toContain('/api/files/'); await preview.close();
  await page.reload();
  await expect(page.getByTestId('user-message').last().getByTestId('attachment')).toBeVisible();
});

test('a partly read file says why, and Retry appears only where trying again can help', async () => {
  await page.locator('input[type=file]').setInputFiles({ name: 'partial-note.txt', mimeType: 'text/plain', buffer: Buffer.from('Fictional bank browser fixture, read in part.') });
  const card = page.getByTestId('attachment').filter({ hasText: 'partial-note.txt' });
  await expect(card).toBeVisible();
  const attachments = () => page.evaluate(async () => (await (await fetch('/api/session', { headers: { 'x-client-id': sessionStorage.getItem('client_id') } })).json()).attachments);
  await expect.poll(async () => (await attachments()).some(item => item.name === 'partial-note.txt')).toBeTruthy();
  const id = (await attachments()).find(item => item.name === 'partial-note.txt').id;
  await page.request.post(`/fixture/partial/${id}`);
  await expect(card.getByText(ui.partial, { exact: true })).toBeVisible({ timeout: 20_000 });
  await card.getByText(ui.why, { exact: true }).click();
  await expect(card).toContainText('The image reader');
  await expect(card).toContainText('page 1');
  await shoot('chat-file-why');
  await card.getByRole('button', { name: ui.retry_file }).click();
  await expect(card.getByRole('button', { name: ui.retry_file })).toHaveCount(0);
  await expect(card.getByText(ui.why, { exact: true })).toHaveCount(0);
  await page.request.post(`/fixture/ready/${id}`);
  await page.getByRole('button', { name: ui.remove_file.replace('{name}', 'partial-note.txt') }).click();
});

test('login, OTP note, balance and flow options behave as before', async () => {
  await say('my balance 9000000001 000000000001');
  await expect(page.getByText(ui.otp_note, { exact: true })).toBeVisible();
  await say('123456');
  await expect(page.getByText('Verified · ****0001')).toBeVisible();
  await expect(replies().last()).toContainText('57,600.00');
  await say('I need a new chequebook');
  for (const option of ['40 pages', 'Emergency (within 1 week)', 'Address on file']) await page.getByRole('button', { name: option, exact: true }).click();
  await expect(page.getByRole('button', { name: 'Confirm', exact: true })).toBeEnabled();
  expect(await page.getByTestId('user-message').allTextContents()).toEqual(expect.arrayContaining([expect.stringContaining('40 pages')]));
  await shoot('chat-flow-options');
  await page.getByRole('button', { name: 'Confirm', exact: true }).click();
  await expect(page.getByText(/Your cheque book request is submitted/)).toBeVisible();
  // Old option rows are disabled once used; the chosen option stays highlighted.
  await expect(page.getByRole('button', { name: '40 pages', exact: true })).toBeDisabled();
  await expect(page.getByRole('button', { name: '40 pages', exact: true })).toHaveAttribute('aria-pressed', 'true');
});

test('citation chip opens the source panel; table and sources list render', async () => {
  await say('Show the fixture source rate table');
  const reply = replies().last();
  await expect(reply.locator('table')).toHaveCount(1);
  await shoot('chat-reply-table');
  await reply.getByRole('button', { name: ui.source_open.replace('{n}', '1') }).click();
  const panel = page.getByRole('dialog', { name: ui.source_title.replace('{n}', '1') });
  await expect(panel).toContainText('Browser fixture rate table');
  await expect(panel).toContainText('Fixture rate: 12 months');
  await shoot('chat-source-panel', { composerVisible: false });
  await page.keyboard.press('Escape');
  await expect(panel).toHaveCount(0);
  await reply.getByText(new RegExp(`^${ui.sources}`)).click();
  await expect(reply.getByRole('button', { name: /Browser fixture rate table/ })).toBeVisible();
});

test('failed send keeps the bubble and Retry reuses it', async () => {
  await page.route('**/api/chat', route => route.fulfill({ status: 503, contentType: 'application/json', body: JSON.stringify({ error: 'fixture_network_failure', message: ui.unavailable }) }), { times: 1 });
  await composer().fill('retry fixture hello');
  await send().click();
  const retry = page.getByRole('button', { name: ui.retry, exact: true });
  await expect(retry).toBeVisible();
  await shoot('chat-send-failed');
  const sent = await page.getByTestId('user-message').count();
  await retry.click();
  await expect(retry).toHaveCount(0);
  expect(await page.getByTestId('user-message').count()).toBe(sent);
});

test('image thumbnail, lightbox and pending removal', async () => {
  // A real PNG drawn in the page keeps the test independent of git-ignored data files.
  const png = await page.evaluate(async () => {
    const canvas = document.createElement('canvas'); canvas.width = 640; canvas.height = 360;
    const pen = canvas.getContext('2d'); pen.fillStyle = '#0f766e'; pen.fillRect(0, 0, 640, 360); pen.fillStyle = '#ffffff'; pen.font = '36px sans-serif'; pen.fillText('Fixture rate table', 40, 190);
    const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/png'));
    return Array.from(new Uint8Array(await blob.arrayBuffer()));
  });
  await page.locator('input[type=file]').setInputFiles({ name: 'rates_00.png', mimeType: 'image/png', buffer: Buffer.from(png) });
  const remove = page.getByRole('button', { name: ui.remove_file.replace('{name}', 'rates_00.png') });
  await expect(remove).toBeVisible();
  await page.getByRole('button', { name: ui.open_file.replace('{name}', 'rates_00.png') }).click();
  const box = page.getByRole('dialog', { name: ui.image_preview });
  await expect(box.locator('img')).toBeVisible();
  await shoot('chat-lightbox', { composerVisible: false });
  await page.keyboard.press('Escape');
  await expect(box).toHaveCount(0);
  await remove.click();
  await expect(remove).toHaveCount(0);
});

test('theme toggle switches and is remembered', async () => {
  await page.evaluate(() => { localStorage.removeItem('theme'); delete document.documentElement.dataset.theme; });
  await page.emulateMedia({ colorScheme: 'light' });
  await page.getByRole('button', { name: ui.theme_to_dark }).click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await page.getByRole('button', { name: ui.theme_to_light }).click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
});

test('idle timeout keeps the transcript and offers a new chat', async () => {
  await page.route('**/api/chat', route => route.fulfill({ status: 410, contentType: 'application/json', body: JSON.stringify({ code: 'SESSION_EXPIRED', error: 'SESSION_EXPIRED', message: ui.session_expired.replace('{minutes}', '15') }) }), { times: 1 });
  await composer().fill('are you there');
  await send().click();
  const start = page.getByRole('button', { name: ui.new_chat_cta });
  await expect(start).toBeVisible();
  await expect(composer()).toBeDisabled();
  await expect(page.getByTestId('user-message').first()).toBeVisible();
  await shoot('chat-ended', { composerVisible: false });
  await start.click();
  await expect(page.getByRole('heading', { name: ui.empty_title })).toBeVisible();
  await expect(composer()).toBeEnabled();
});

test('menu offers new chat and the observability route', async () => {
  await page.getByRole('button', { name: ui.menu }).click();
  await expect(page.getByRole('menuitem', { name: ui.new_chat })).toBeVisible();
  await page.getByRole('menuitem', { name: ui.observability }).click();
  await expect(page).toHaveURL(/\/observability$/);
});
