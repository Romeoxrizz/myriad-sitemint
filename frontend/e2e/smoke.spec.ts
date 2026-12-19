import { expect, test } from '@playwright/test';

/**
 * End-to-end smoke tests. These need the backend running on port 8000 and a
 * public URL that is safe to scan. Set E2E_TARGET_URL to override the default.
 * Run: npm run e2e
 */
const TARGET = process.env.E2E_TARGET_URL || 'https://example.com';

test('landing page renders and links to the app', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByRole('heading', { level: 1 })).toContainText("Know what's broken");
  await expect(page.getByRole('button', { name: /start free audit/i })).toBeVisible();
  await expect(page.getByRole('link', { name: /open app/i })).toBeVisible();
});

test('rejects an unsafe local URL', async ({ page }) => {
  const apiAvailable = await page.request.get('http://127.0.0.1:8000/api/health').then((r) => r.ok()).catch(() => false);
  test.skip(!apiAvailable, 'Backend API is not running on port 8000');
  await page.goto('/');
  await page.getByLabel('Website URL').fill('http://127.0.0.1');
  await page.getByRole('button', { name: /start free audit/i }).click();
  await expect(page.getByText(/cannot be scanned/i)).toBeVisible();
});

test('full audit journey on a public test site', async ({ page }) => {
  const apiAvailable = await page.request.get('http://127.0.0.1:8000/api/health').then((r) => r.ok()).catch(() => false);
  test.skip(!apiAvailable, 'Backend API is not running on port 8000');
  await page.goto('/app/new');
  await page.getByLabel('Website URL').fill(TARGET);
  await page.getByLabel('Page limit').fill('3');
  await page.getByRole('button', { name: /start audit/i }).click();
  await expect(page).toHaveURL(/\/app\/scans\/[a-f0-9]+\/live/, { timeout: 15_000 });
  await expect(page).toHaveURL(/\/app\/scans\/[a-f0-9]+$/, { timeout: 90_000 });
  await expect(page.getByText('Category scores')).toBeVisible();
  await expect(page.getByRole('link', { name: /SEO/ }).first()).toBeVisible();
  await page.getByRole('link', { name: /Report/ }).first().click();
  await expect(page.getByTitle('Audit report preview')).toBeVisible();
});
