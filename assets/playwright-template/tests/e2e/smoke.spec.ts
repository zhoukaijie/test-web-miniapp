import { expect, test } from '@playwright/test';

test('entry page renders', async ({ page }) => {
  await page.goto('/');
  await expect(page.locator('body')).toBeVisible();

  const text = await page.locator('body').innerText();
  expect(text.trim().length).toBeGreaterThan(0);
});
