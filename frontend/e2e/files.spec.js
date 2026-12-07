import { expect, test } from '@playwright/test';
import { goto, openObs, shoot, ui } from './helpers.js';

// Stage 4: the file the system worked on, how well it was read, and where retrieved chunks came from.
// The fixture seeds one sample of every type (scripts/seed_files.py): bank pdf, pptx (text only, no LibreOffice), xlsx, csv, md, txt, json, docx,
// customer images and scanned PDFs read by OCR and the VLM, and one customer upload whose stored original has expired.
const DOCS = ui.obs.pages[12], RETRIEVED = ui.obs.pages[13];

async function openDocument(page, name) {
  await page.getByLabel(`${ui.obs.search} (${DOCS})`).fill(name);
  await page.getByRole('table', { name: DOCS }).getByRole('link', { name: new RegExp(name.replace('.', '\\.')) }).first().click();
  const drawer = page.getByRole('dialog', { name: ui.obs.document_title });
  await expect(drawer.getByTestId('document-viewer')).toBeVisible();
  return drawer;
}

async function closeDrawer(page) {
  await page.keyboard.press('Escape');
  await expect(page.getByRole('dialog')).toHaveCount(0);
}

test.describe('documents page', () => {
  test('lists customer uploads and bank documents of every type with status, pages and chunks', async ({ page }) => {
    await openObs(page);
    await goto(page, 12);
    const table = page.getByRole('table', { name: DOCS });
    await expect(table).toBeVisible();
    for (const name of ['sample_rate_card.pdf', 'sample_offers.pptx', 'sample_fees.xlsx', 'sample_eligibility.csv', 'sample_savings_faq.md', 'sample_fraud_policy.txt', 'sample_products.json', 'rates.png']) {
      await page.getByLabel(`${ui.obs.search} (${DOCS})`).fill(name);
      await expect(table.getByRole('link', { name: new RegExp(name.replace('.', '\\.')) }).first()).toBeVisible();
    }
    await page.getByLabel(`${ui.obs.search} (${DOCS})`).fill('');
    await expect(page.getByText(ui.obs.owner_customer).first()).toBeVisible();
    await expect(page.getByText(ui.obs.owner_bank).first()).toBeVisible();
    await shoot(page, 'files-documents');
  });

  test('a spreadsheet opens as a table per sheet with row numbers', async ({ page }) => {
    await openObs(page);
    await goto(page, 12);
    const drawer = await openDocument(page, 'sample_fees.xlsx');
    await expect(drawer.getByTestId('table-preview')).toContainText('NEFT online');
    await expect(drawer.getByTestId('table-preview').locator('tbody tr').first().locator('td').first()).toHaveText('1');
    await drawer.getByRole('navigation', { name: ui.obs.page_strip }).getByRole('button', { name: 'Cards' }).click();
    await expect(drawer.getByTestId('table-preview')).toContainText('Platinum debit');
    await shoot(page, 'files-xlsx');
  });

  test('markdown, text and json open as numbered text and are never rendered as markup', async ({ page }) => {
    await openObs(page);
    await goto(page, 12);
    let drawer = await openDocument(page, 'sample_savings_faq.md');
    await expect(drawer.getByTestId('text-preview')).toContainText('# Savings account FAQ');
    await expect(drawer.getByTestId('text-preview').locator('span').first()).toHaveText('1');
    await expect(drawer.locator('h1')).toHaveCount(0);
    await shoot(page, 'files-md');
    await closeDrawer(page);
    drawer = await openDocument(page, 'sample_products.json');
    await expect(drawer.getByTestId('text-preview')).toContainText('"home_loan": {');
    await closeDrawer(page);
    // docx has no image preview: it gets the same text preview.
    drawer = await openDocument(page, 'sample_card_policy.docx');
    await expect(drawer.getByTestId('text-preview')).toContainText('Cheque books');
  });

  test('a deck is a text preview slide by slide when LibreOffice is not there', async ({ page }) => {
    await openObs(page);
    await goto(page, 12);
    const drawer = await openDocument(page, 'sample_offers.pptx');
    await expect(drawer.getByText(ui.obs.preview_text_only)).toBeVisible();
    await expect(drawer.getByTestId('text-preview')).toContainText('Festive offers');
    await drawer.getByRole('navigation', { name: ui.obs.page_strip }).getByRole('button', { name: 'Slide 2' }).click();
    await expect(drawer.getByTestId('text-preview')).toContainText('Platinum debit | 5 percent cashback');
    await shoot(page, 'files-pptx-text');
  });

  test('a pdf has a thumbnail strip and the page beside its extracted text', async ({ page }) => {
    await openObs(page);
    await goto(page, 12);
    const drawer = await openDocument(page, 'sample_rate_card.pdf');
    const strip = drawer.getByRole('navigation', { name: ui.obs.page_strip });
    await expect(strip.getByTestId('preview-frame')).toHaveCount(3);
    await expect(drawer.getByTestId('preview-frame').first().locator('img')).toHaveJSProperty('complete', true);
    await strip.getByRole('button', { name: 'Page 2' }).click();
    await expect(drawer.getByTestId('extracted-text')).toContainText('Home loan eligibility');
    await expect(drawer.getByText(ui.obs.demo_copy)).toHaveCount(0);
    await shoot(page, 'files-pdf');
  });

  test('an image upload shows the OCR check: boxes by confidence, click for text, field rows, full size', async ({ page }) => {
    await openObs(page);
    await goto(page, 12);
    const drawer = await openDocument(page, 'rates.png');
    await expect(drawer.getByTestId('unredacted-label')).toHaveText(ui.obs.demo_copy);
    const check = drawer.getByTestId('ocr-check');
    await expect(check.getByTestId('preview-frame').locator('img')).toHaveJSProperty('complete', true);
    await expect(check.getByTestId('ocr-box').first()).toBeVisible();
    await expect(check.locator('[data-band=high]').first()).toBeVisible();
    await expect(check.locator('[data-band=low]').first()).toBeVisible();
    await expect(check.getByTestId('ocr-stats')).toContainText(ui.obs.ocr_blocks);
    // Click a box: its text and confidence appear.
    await check.getByTestId('ocr-box').first().dispatchEvent('click');
    await expect(check.getByTestId('ocr-picked')).toContainText(ui.obs.ocr_confidence);
    // Click a field row: its box is marked on the image.
    await expect(check.getByTestId('field-box')).toHaveCount(0);
    await check.getByRole('button', { name: 'row 2 / col General' }).click();
    await expect(check.getByTestId('field-box')).toBeVisible();
    await expect(check.getByTestId('ocr-picked')).toContainText(ui.obs.match_mismatch);
    // The toggle hides the boxes.
    await check.getByRole('switch', { name: ui.obs.ocr_boxes }).click();
    await expect(check.getByTestId('ocr-box')).toHaveCount(0);
    await check.getByRole('switch', { name: ui.obs.ocr_boxes }).click();
    await shoot(page, 'files-ocr-check');
    await check.getByRole('button', { name: ui.obs.full_size }).click();
    await expect(page.getByTestId('lightbox')).toBeVisible();
    await expect(page.getByTestId('lightbox').getByTestId('preview-frame')).toBeVisible();
    await shoot(page, 'files-lightbox');
    await page.keyboard.press('Escape');
    await expect(page.getByTestId('lightbox')).toHaveCount(0);
    await expect(drawer).toBeVisible();
  });

  test('a scanned pdf marks the page that needs a look and counts mismatched fields', async ({ page }) => {
    await openObs(page);
    await goto(page, 12);
    const drawer = await openDocument(page, 'statement.pdf');
    const strip = drawer.getByRole('navigation', { name: ui.obs.page_strip });
    await expect(strip.getByText(ui.obs.flagged)).toHaveCount(1);
    await strip.getByRole('button', { name: 'Page 2' }).click();
    await expect(drawer.getByTestId('ocr-stats')).toContainText(ui.obs.ocr_mismatched);
    await shoot(page, 'files-scanned-pdf');
  });

  test('an expired preview keeps the numbers and the field table and says why the image is gone', async ({ page }) => {
    await openObs(page);
    await goto(page, 12);
    const drawer = await openDocument(page, 'old_rates.png');
    await expect(drawer.getByTestId('preview-expired')).toContainText(ui.obs.preview_expired);
    await expect(drawer.getByTestId('preview-frame')).toHaveCount(0);
    await expect(drawer.getByRole('table', { name: ui.obs.field_table })).toBeVisible();
    await shoot(page, 'files-expired');
  });

  test('empty and error states', async ({ page }) => {
    await openObs(page);
    await page.route('**/api/obs/documents*', route => route.fulfill({ status: 200, json: { meta: { from: '', to: '', rows: { traces: 0, spans: 0 }, capped: [] }, items: [], next_cursor: null } }));
    await goto(page, 12);
    await expect(page.getByRole('heading', { name: ui.obs.no_documents })).toBeVisible();
    await shoot(page, 'files-documents-empty');
    await page.unroute('**/api/obs/documents*');
    await page.route('**/api/obs/documents*', route => route.fulfill({ status: 500, json: {} }));
    await page.getByRole('button', { name: ui.obs.refresh }).click();
    await expect(page.getByRole('alert')).toContainText(ui.obs.load_error);
  });
});

test.describe('retrieved documents page', () => {
  test('lists every retrieved passage with its location, scores, used and cited, plus the cards', async ({ page }) => {
    await openObs(page);
    await goto(page, 13);
    const table = page.getByRole('table', { name: ui.obs.ret_table });
    await expect(table.locator('tbody tr').first()).toBeVisible();
    await expect(table).toContainText(/page \d|slide \d|sheet |lines? \d|\$\./);
    await expect(page.getByTestId('never-retrieved')).toContainText('sample_card_policy.docx');
    await expect(page.getByText(ui.obs.top_pages)).toBeVisible();
    await shoot(page, 'files-retrieved');
  });

  test('filters by document, location and cited', async ({ page }) => {
    await openObs(page);
    await goto(page, 13);
    await page.getByLabel(ui.obs.filter_document).fill('rate_card');
    await expect(page).toHaveURL(/document=rate_card/);
    const table = page.getByRole('table', { name: ui.obs.ret_table });
    await expect(table.locator('tbody tr').first()).toContainText('sample_rate_card.pdf');
    for (const text of await table.locator('tbody tr td:nth-child(3)').allTextContents()) expect(text).toBe('sample_rate_card.pdf');
    await page.getByLabel(ui.obs.filter_location).fill('page 2');
    await expect(page).toHaveURL(/location=page/);
    for (const text of await table.locator('tbody tr td:nth-child(4)').allTextContents()) expect(text).toBe('page 2');
    await page.getByLabel(ui.obs.filter_cited, { exact: true }).selectOption('true');
    await expect(page.getByLabel(ui.obs.filter_cited, { exact: true })).toHaveValue('true');
    await expect(table.locator('tbody tr').first()).toContainText(ui.obs.cited);
  });

  test('a cited pdf hit opens the page with the passage marked and the answer sentence that cited it', async ({ page }) => {
    await openObs(page);
    await goto(page, 13);
    await page.getByLabel(ui.obs.filter_document).fill('rate_card');
    await page.getByLabel(ui.obs.filter_cited, { exact: true }).selectOption('true');
    const table = page.getByRole('table', { name: ui.obs.ret_table });
    await table.locator('tbody tr').first().getByRole('link').first().click();
    const drawer = page.getByRole('dialog', { name: ui.obs.ret_drawer_title });
    await expect(drawer.getByTestId('retrieval-detail')).toBeVisible();
    await expect(drawer.getByTestId('hit-location')).toHaveText(/page \d/);
    await expect(drawer.getByTestId('preview-frame').locator('img')).toHaveJSProperty('complete', true);
    await expect(drawer.getByTestId('highlight').first()).toBeVisible();
    await expect(drawer.getByTestId('chunk-text')).not.toBeEmpty();
    await expect(drawer.getByTestId('cited-sentences')).toContainText('[1]');
    await shoot(page, 'files-retrieved-pdf');
    // The trace behind it keeps a link back to this page.
    await drawer.getByRole('link', { name: ui.obs.open_trace }).click();
    await expect(page).toHaveURL(/\/observability\/traces\/r-/);
    await page.getByRole('link', { name: ui.obs.open_retrieved }).click();
    await expect(page).toHaveURL(/\/observability\/retrieved\?.*trace=r-/);
    await expect(page.getByTestId('retrieval-detail')).toBeVisible();
  });

  test('a spreadsheet hit marks its rows and a text hit marks its lines', async ({ page }) => {
    await openObs(page);
    await goto(page, 13);
    await page.getByLabel(ui.obs.filter_document).fill('fees');
    const table = page.getByRole('table', { name: ui.obs.ret_table });
    await table.locator('tbody tr').first().getByRole('link').first().click();
    const drawer = page.getByRole('dialog', { name: ui.obs.ret_drawer_title });
    await expect(drawer.getByTestId('table-preview').locator('[data-hit]').first()).toBeVisible();
    await shoot(page, 'files-retrieved-xlsx');
    await page.keyboard.press('Escape');
    await page.getByLabel(ui.obs.filter_document).fill('fraud');
    await table.locator('tbody tr').first().getByRole('link').first().click();
    await expect(page.getByRole('dialog', { name: ui.obs.ret_drawer_title }).getByTestId('text-preview').locator('[data-hit]').first()).toBeVisible();
  });
});

test.describe('trace and OCR page links', () => {
  test('the OCR page opens the stored image with its boxes from a comparison', async ({ page }) => {
    await openObs(page);
    await goto(page, 7);
    await page.getByRole('table', { name: ui.obs.compare_table }).getByRole('button', { name: ui.obs.show_texts }).first().click();
    const drawer = page.getByRole('dialog', { name: ui.obs.compare_title });
    await drawer.getByRole('tab', { name: ui.obs.tab_preview }).click();
    await expect(drawer.getByTestId('ocr-check')).toBeVisible();
    await expect(drawer.getByTestId('ocr-box').first()).toBeVisible();
    await shoot(page, 'files-ocr-page');
    // The trace of that ingestion has a Preview tab with the whole file.
    await drawer.getByRole('tab', { name: ui.obs.tab_compare }).click();
    await drawer.getByRole('link', { name: ui.obs.open_trace }).click();
    await expect(page).toHaveURL(/\/observability\/traces\/r-/);
    await page.getByRole('tab', { name: ui.obs.tab_preview }).click();
    await expect(page.getByTestId('document-viewer')).toBeVisible();
    await shoot(page, 'files-trace-preview');
  });
});
