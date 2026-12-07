import { test, expect } from '@playwright/test';

// Memos made by earlier tests stay in the database, so each test uses unique text
const unique = (label) => `${label} ${Date.now()}`;

// Create a memo through the UI and leave the browser on its show page
async function createMemo(page, text) {
  await page.goto('/');
  await page.getByRole('button', { name: 'New memo' }).click();
  await page.getByRole('textbox').fill(text);
  await page.getByRole('button', { name: 'Commit' }).click();
  await expect(page).toHaveURL(/\/memos\/\d+$/);
}

test('new memo is rendered as markdown and listed by its heading', async ({ page }) => {
  const title = unique('Shopping');
  await createMemo(page, `intro line\n# ${title}\n- milk\n- **eggs**`);

  await expect(page.getByRole('heading', { name: title })).toBeVisible();
  await expect(page.getByRole('listitem').filter({ hasText: 'milk' })).toBeVisible();
  await expect(page.locator('strong', { hasText: 'eggs' })).toBeVisible();

  await page.getByRole('button', { name: 'Back' }).click();
  await expect(page.getByRole('link', { name: title })).toBeVisible();
});

test('memo without a heading is listed by its first line', async ({ page }) => {
  const firstLine = unique('just a note');
  await createMemo(page, `\n${firstLine}\nsecond line`);

  await page.goto('/');
  await expect(page.getByRole('link', { name: firstLine })).toBeVisible();
});

test('edit then commit saves the change', async ({ page }) => {
  await createMemo(page, `# ${unique('Before')}`);
  const after = unique('After');

  await page.getByRole('button', { name: 'Edit' }).click();
  await page.getByRole('textbox').fill(`# ${after}`);
  await page.getByRole('button', { name: 'Commit' }).click();

  await expect(page).toHaveURL(/\/memos\/\d+$/);
  await expect(page.getByRole('heading', { name: after })).toBeVisible();
});

test('edit then cancel keeps the original', async ({ page }) => {
  const original = unique('Original');
  await createMemo(page, `# ${original}`);

  await page.getByRole('button', { name: 'Edit' }).click();
  await expect(page.getByRole('textbox')).toHaveValue(`# ${original}`);
  await page.getByRole('textbox').fill('# Discarded');
  await page.getByRole('button', { name: 'Cancel' }).click();

  await expect(page).toHaveURL(/\/memos\/\d+$/);
  await expect(page.getByRole('heading', { name: original })).toBeVisible();
});

test('delete asks for confirmation', async ({ page }) => {
  const title = unique('Doomed');
  await createMemo(page, `# ${title}`);

  // Dismissing the dialog keeps the memo
  page.once('dialog', (dialog) => dialog.dismiss());
  await page.getByRole('button', { name: 'Delete' }).click();
  await expect(page.getByRole('heading', { name: title })).toBeVisible();

  // Accepting it deletes the memo and returns to the list
  page.once('dialog', (dialog) => dialog.accept());
  await page.getByRole('button', { name: 'Delete' }).click();
  await expect(page).toHaveURL('/');
  await expect(page.getByRole('button', { name: 'New memo' })).toBeVisible();
  await expect(page.getByRole('link', { name: title })).toHaveCount(0);
});

test('committing a blank new memo creates nothing', async ({ page, request }) => {
  const before = (await (await request.get('/api/memos')).json()).length;

  await page.goto('/');
  await page.getByRole('button', { name: 'New memo' }).click();
  await page.getByRole('textbox').fill('   \n\t\n  ');
  await page.getByRole('button', { name: 'Commit' }).click();

  await expect(page).toHaveURL('/');
  const after = (await (await request.get('/api/memos')).json()).length;
  expect(after).toBe(before);
});

test('cancelling a new memo returns to the list', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'New memo' }).click();
  await page.getByRole('button', { name: 'Cancel' }).click();
  await expect(page).toHaveURL('/');
});

test('reloading a memo page still shows the memo', async ({ page }) => {
  const title = unique('Reload me');
  await createMemo(page, `# ${title}`);
  await page.reload();
  await expect(page.getByRole('heading', { name: title })).toBeVisible();
});
