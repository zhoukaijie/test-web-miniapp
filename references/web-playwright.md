# Web Playwright Reference

## Use This Path For

- Browser apps built with React, Vue, Angular, Svelte, Next.js, Nuxt, Vite, Webpack, or plain HTML.
- User-flow tests such as login, search, checkout, CRUD, file upload, permissions, dashboards, and responsive layouts.
- Regression tests that need screenshots, traces, videos, console logs, network events, or cross-browser coverage.

## Setup Rules

1. Reuse the repo package manager: `pnpm`, `yarn`, `npm`, then `bun`, in that order based on lockfiles.
2. If Playwright already exists, extend the existing config instead of replacing it.
3. If no Playwright setup exists, scaffold:
   - `playwright.config.ts`
   - `tests/e2e/smoke.spec.ts`
   - `test:e2e` package script
4. Configure `webServer` only when the repo has an obvious dev command. Prefer the project's existing dev server command.
5. Keep traces, screenshots, and videos on failure, not always, unless the user asks for visual evidence.

## Test Shape

Prefer tests that read like user behavior:

```ts
import { test, expect } from '@playwright/test';

test('user can submit the contact form', async ({ page }) => {
  await page.goto('/contact');
  await page.getByLabel('Name').fill('Test User');
  await page.getByLabel('Email').fill('test@example.com');
  await page.getByRole('button', { name: /submit/i }).click();
  await expect(page.getByText(/thank you/i)).toBeVisible();
});
```

## Locator Priority

1. `getByRole` with accessible name.
2. `getByLabel`, `getByPlaceholder`, `getByText` when stable.
3. `getByTestId` when the UI has or should gain stable test IDs.
4. CSS selectors only for structural targets that are unlikely to change.
5. Avoid nth-child selectors, generated class names, animation classes, and localized text that changes by environment.

## Data Setup

Use the UI only for the behavior under test. Prepare prerequisite data through faster and more deterministic paths:

- API calls for test users, products, orders, or feature flags.
- Fixtures under `tests/fixtures/`.
- Local seed scripts or test database transactions.
- Playwright `storageState` for authenticated sessions when login is not the subject of the test.

## Debug Loop

When a test fails:

1. Rerun the single failing test with `--headed` or `--debug` if visual inspection helps.
2. Inspect the Playwright trace, screenshot, console output, and network failures.
3. Classify the failure before editing:
   - App bug: UI or behavior differs from expected product behavior.
   - Test bug: selector, wait, assertion, or setup is wrong.
   - Environment issue: dev server, port, browser binary, auth, or config is broken.
   - Data issue: missing seed, stale fixture, duplicate account, or permission mismatch.
4. Fix the smallest cause and rerun the focused test.

## Useful Commands

```bash
npx playwright test
npx playwright test tests/e2e/smoke.spec.ts
npx playwright test --project=chromium
npx playwright test --headed
npx playwright test --debug
npx playwright show-report
```
