# CI Reporting Reference

## Local First

Make tests pass locally before adding CI. A good local command should be usable by both Codex and humans:

```bash
npm run test:e2e
```

or:

```bash
npm run test:miniapp
```

## Reports

Collect at least one machine-readable report and one human-readable artifact when possible:

- Playwright HTML report.
- Playwright JSON report.
- JUnit XML for CI annotations.
- Screenshots and videos on failure.
- Trace files for Playwright failures.
- Mini program screenshots or captured page data.

Use `scripts/summarize_test_results.py` to turn JSON reports into a concise Markdown summary.

## CI Defaults

For Playwright:

- Install dependencies using the repo package manager.
- Install browser binaries before running tests.
- Run headless.
- Upload `playwright-report/` and `test-results/` on failure.
- Use one browser for smoke, multiple browsers for scheduled or pre-release runs.

For mini programs:

- Treat CI as environment-specific.
- Prefer local or dedicated Mac/Windows runners when WeChat Developer Tools is required.
- Separate build validation from UI automation if the developer tool cannot run reliably in CI.

## Final Summary Format

```md
## Test Summary

- Command: `npm run test:e2e`
- Result: 8 passed, 1 failed
- Failed area: checkout submit
- Classification: app bug
- Evidence: screenshot and trace in `test-results/...`
- Next step: fix disabled submit state after validation error
```
