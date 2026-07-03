# Test Strategy Reference

## Choose The Smallest Useful Test

Start with a smoke test before broad regression:

1. The app starts.
2. The main route or mini program page opens.
3. A critical visible element is present.
4. One high-value user action succeeds.

Add deeper tests only after the smoke test is stable.

## Coverage Layers

- Smoke: one or two critical paths that prove the app can run.
- Regression: core product flows that should never break.
- Form and validation: required fields, invalid values, duplicate submission, disabled states.
- Auth and permission: logged out, logged in, expired session, role differences.
- Error states: network failure, empty data, backend validation, rate limits.
- Responsive/device: mobile, tablet, desktop, mini program simulator device differences.
- Visual: screenshot comparison only for stable UI areas.

## Testing With Development

For bug-fixing work:

1. Reproduce through an automated test or focused automation script.
2. Make the assertion express the desired product behavior.
3. Fix product code.
4. Rerun the focused test.
5. Consider adding a narrower unit/component test if the E2E path is expensive.

## Test Data

Prefer deterministic data:

- Fixture JSON for static inputs.
- API setup for entities.
- Dedicated test accounts.
- Isolated local database or test tenant.
- Unique suffixes for names/emails to avoid collisions.

Clean up created data when tests affect shared environments.

## What Not To Automate First

Delay these until the core path is stable:

- Highly animated UI.
- Third-party CAPTCHA.
- Real payment confirmation.
- Push notifications.
- External identity providers without a test bypass.
- Broad screenshot snapshots across unstable content.
