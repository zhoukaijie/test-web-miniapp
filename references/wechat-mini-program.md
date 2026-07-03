# WeChat Mini Program Reference

## Use This Path For

- Native WeChat mini programs with `project.config.json`, `app.json`, WXML/WXSS/JS/TS.
- Taro, uni-app, Mpx, or other frameworks that compile to a WeChat mini program project.
- Tests that need to open pages, tap elements, input values, inspect page data, call mini program APIs, or capture screenshots through WeChat Developer Tools.

## Required Local State

Mini program UI automation usually depends on WeChat Developer Tools:

1. WeChat Developer Tools is installed.
2. The project can compile in the developer tool manually.
3. The developer tool automation or service port is enabled in settings.
4. The test knows the real mini program `projectPath`. For framework projects, this may be a compiled output directory rather than the repo root.
5. Environment variables can point to local paths:
   - `MINIAPP_PROJECT_PATH`
   - `WECHAT_DEVTOOLS_CLI`
   - `MINIAPP_PAGE`
   - `MINIAPP_AUTOMATOR_PORT`

If those values are unknown, inspect `project.config.json`, `project.private.config.json`, framework config, `package.json` scripts, and build output directories such as `dist`, `dist/weapp`, `dist/build/mp-weixin`, or `miniprogram`.

## Setup Rules

1. Prefer `miniprogram-automator` with Jest for generic WeChat mini program E2E tests.
2. Reuse existing framework E2E tooling if the repo already has it, especially for Mpx or an established team wrapper.
3. Do not upload, preview, or publish a mini program as part of an E2E test unless the user asks. Keep E2E separate from release automation.
4. Keep tests serial unless the project and developer tool setup are known to support parallel runs.

## Test Shape

```js
const automator = require('miniprogram-automator');

describe('mini program smoke', () => {
  let miniProgram;
  let page;

  beforeAll(async () => {
    const projectPath = process.env.MINIAPP_PROJECT_PATH || process.cwd();
    const launchOptions = { projectPath, timeout: 30000 };

    if (process.env.WECHAT_DEVTOOLS_CLI) {
      launchOptions.cliPath = process.env.WECHAT_DEVTOOLS_CLI;
    }

    if (process.env.MINIAPP_AUTOMATOR_PORT) {
      launchOptions.port = Number(process.env.MINIAPP_AUTOMATOR_PORT);
    }

    miniProgram = await automator.launch(launchOptions);
    page = await miniProgram.reLaunch(process.env.MINIAPP_PAGE || '/pages/index/index');
    await page.waitFor(1000);
  }, 60000);

  afterAll(async () => {
    if (miniProgram) await miniProgram.close();
  });

  test('opens first page', async () => {
    const stack = await miniProgram.pageStack();
    expect(stack.length).toBeGreaterThan(0);
  });
});
```

## UI Operations

Common actions:

- `await miniProgram.reLaunch('/pages/index/index')`
- `await page.waitFor(1000)`
- `const element = await page.$('#submit')`
- `await element.tap()`
- `await element.input('text')`
- `const data = await page.data()`
- `await page.screenshot()`

Selectors depend on WXML structure and framework output. Prefer explicit IDs or stable test hooks on interactive elements.

## Debug Loop

When mini program tests fail:

1. Confirm the project opens manually in WeChat Developer Tools.
2. Confirm the automation service port is enabled.
3. Confirm `projectPath` points to the compiled mini program root, not the wrong workspace folder.
4. Run one focused Jest file with `--runInBand`.
5. Inspect screenshots and page data.
6. Classify failures as app bug, test bug, toolchain issue, build issue, or local developer tool issue.

## Boundaries

Avoid production payments, live order submission, message sending, irreversible account changes, or publishing operations unless the user explicitly asks and provides a safe test environment.
