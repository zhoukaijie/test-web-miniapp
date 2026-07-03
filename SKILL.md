---
name: test-web-miniapp
description: Build, run, and diagnose automated tests for Web apps and mini program apps. Use when Codex is asked to add Playwright tests, test a browser UI, automate form filling and user flows, infer test data from source code, generate fixtures from forms/schemas/APIs/models, test WeChat/Taro/uni-app/Mpx/native mini programs, scaffold E2E tests, run regression or smoke tests, inspect failed UI tests, summarize screenshots/traces/logs, or pair with development by reproducing a bug through UI automation before fixing it.
---

# Test Web Miniapp

## Overview

Use this skill to make Codex a testing partner for Web and mini program projects. Keep the loop concrete: inspect the project, choose the right runner, scaffold the smallest useful test, run it, diagnose failures from artifacts, then update code or tests and verify again.

## Workflow

1. Inspect the project before changing files.
   - Run `scripts/detect_project.py <project-root>` to identify package manager, framework, existing test stack, Web entrypoints, and mini program configuration.
   - When the user asks Codex to generate test data, fill forms automatically, or infer inputs from code, run `scripts/analyze_test_targets.py <project-root> --target "<feature>" --json` and read `references/data-generation.md`.
   - Read only the relevant references after detection.

2. Select the test path.
   - For browser Web apps, read `references/web-playwright.md` and prefer Playwright.
   - For WeChat or framework-built mini programs, read `references/wechat-mini-program.md` and prefer `miniprogram-automator` through WeChat Developer Tools.
   - For test design, fixtures, and what to cover first, read `references/test-strategy.md`.
   - For source-backed test data, fixtures, seed/API setup, or blocked data such as CAPTCHA/SMS/payment, read `references/data-generation.md`.
   - For flaky selectors or brittle tests, read `references/selector-and-flakiness.md`.
   - For CI, reports, and handoff summaries, read `references/ci-reporting.md`.

3. Scaffold only what is missing.
   - Use `scripts/scaffold_playwright.mjs` for Web projects.
   - Use `scripts/scaffold_miniprogram_tests.mjs` for mini program projects.
   - Preserve existing test structure, package manager, and naming conventions. Do not overwrite existing config unless the user asks.

4. Prepare test state deliberately.
   - Prefer API/database/fixture setup for preconditions.
   - Generate candidate fixture data with `scripts/generate_test_fixtures.py` when source clues are available, then review blocked and risky values before using them.
   - Use UI automation for the user-critical behavior that needs to be verified.
   - Never use production accounts, production payments, production message sending, or destructive production data unless the user explicitly authorizes it.

5. Run and diagnose.
   - Use `scripts/run_web_tests.mjs` for Playwright runs.
   - Use `scripts/run_miniprogram_tests.mjs` for mini program runs.
   - Use `scripts/summarize_test_results.py` when JSON/JUnit reports are available.
   - When a test fails, classify the cause as app bug, test bug, environment issue, data issue, or external dependency issue before editing.

6. Pair with development.
   - If the user asks to fix a bug, first reproduce it with the smallest automated test or script that reaches the failing UI state.
   - Fix the product code or test code based on evidence, then rerun the focused test.
   - Leave the repo with a repeatable command and a short summary of what was verified.

## Commands

Detect a project:

```bash
python3 /path/to/test-web-miniapp/scripts/detect_project.py /path/to/project
```

Analyze code for routes, fields, endpoints, schemas, and data clues:

```bash
python3 /path/to/test-web-miniapp/scripts/analyze_test_targets.py /path/to/project --target "login" --json
```

Generate candidate test fixtures:

```bash
python3 /path/to/test-web-miniapp/scripts/generate_test_fixtures.py --root /path/to/project --target "login" --output /path/to/project/tests/fixtures/generated/login.json
```

Scaffold Web tests:

```bash
node /path/to/test-web-miniapp/scripts/scaffold_playwright.mjs --root /path/to/project --base-url http://localhost:3000
```

Run Web tests:

```bash
node /path/to/test-web-miniapp/scripts/run_web_tests.mjs --root /path/to/project
```

Scaffold mini program tests:

```bash
node /path/to/test-web-miniapp/scripts/scaffold_miniprogram_tests.mjs --root /path/to/project --project-path /path/to/miniprogram
```

Run mini program tests:

```bash
node /path/to/test-web-miniapp/scripts/run_miniprogram_tests.mjs --root /path/to/project --project-path /path/to/miniprogram
```

Summarize reports:

```bash
python3 /path/to/test-web-miniapp/scripts/summarize_test_results.py --input /path/to/report.json
```

## Output Standard

When finishing a testing task, report:

- What was tested.
- Which command was run.
- Which source clues or fixtures were used for generated test data.
- Pass/fail counts.
- Failure classification and the most likely cause.
- Artifacts produced, such as screenshot, video, trace, HTML report, or JSON report.
- The next fix or test gap when something remains unverified.
