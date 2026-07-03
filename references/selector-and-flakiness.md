# Selector And Flakiness Reference

## Stable Selectors

For Web:

1. Prefer user-facing accessibility selectors: role, label, placeholder, alt text.
2. Use `data-testid` for controls that have no stable accessible name.
3. Add test IDs only where they clarify intent and reduce brittle selectors.

For mini programs:

1. Prefer stable `id` values on WXML nodes.
2. Use explicit test hooks when the framework output changes generated class names.
3. Avoid selectors tied to visual nesting unless there is no better option.

## Waits

Avoid blind sleeps except when the platform gives no better signal.

For Web:

- Prefer locator assertions: `await expect(locator).toBeVisible()`.
- Wait for navigation, response, or specific UI state.
- Avoid `waitForTimeout` unless debugging or dealing with external platform latency.

For mini programs:

- Use `page.waitFor` sparingly after route changes or platform transitions.
- Prefer checking `page.data()`, element state, or visible structure when available.

## Flake Triage

Classify flakiness:

- Race condition: assertion happens before UI state is ready.
- Data collision: reused test account or duplicate entity.
- Environment drift: wrong base URL, stale dev server, stale compiled mini program.
- Selector drift: generated class names, translated text, dynamic order.
- External service: network, auth provider, payment sandbox, feature flags.

Fix the cause, not the symptom. Retries can hide infrastructure noise but should not be the main synchronization strategy.

## Assertion Quality

Good assertions verify outcomes that matter:

- URL changed to expected route.
- Success toast appears.
- New row appears in a list.
- Button becomes disabled during submit and enabled after failure.
- Page data or mini program state reflects the action.

Avoid assertions that only prove an element exists before the action.
