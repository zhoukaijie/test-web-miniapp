#!/usr/bin/env node
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { spawnSync } from 'node:child_process';

function parseArgs(argv) {
  const args = {
    root: process.cwd(),
    baseUrl: 'http://localhost:3000',
    testDir: 'tests/e2e',
    force: false,
    install: false,
  };

  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === '--root') args.root = argv[++i];
    else if (arg === '--base-url') args.baseUrl = argv[++i];
    else if (arg === '--test-dir') args.testDir = argv[++i];
    else if (arg === '--force') args.force = true;
    else if (arg === '--install') args.install = true;
    else if (arg === '--help' || arg === '-h') {
      console.log('Usage: scaffold_playwright.mjs --root <project> [--base-url http://localhost:3000] [--test-dir tests/e2e] [--force] [--install]');
      process.exit(0);
    }
  }

  return args;
}

function readJson(path) {
  if (!existsSync(path)) return null;
  return JSON.parse(readFileSync(path, 'utf8'));
}

function writeJson(path, value) {
  writeFileSync(path, `${JSON.stringify(value, null, 2)}\n`, 'utf8');
}

function detectPackageManager(root) {
  if (existsSync(join(root, 'pnpm-lock.yaml'))) return 'pnpm';
  if (existsSync(join(root, 'yarn.lock'))) return 'yarn';
  if (existsSync(join(root, 'bun.lockb')) || existsSync(join(root, 'bun.lock'))) return 'bun';
  return 'npm';
}

function packageRunCommand(pm, scriptName) {
  if (pm === 'pnpm') return `pnpm ${scriptName}`;
  if (pm === 'yarn') return `yarn ${scriptName}`;
  if (pm === 'bun') return `bun run ${scriptName}`;
  return `npm run ${scriptName}`;
}

function packageExec(pm) {
  if (pm === 'pnpm') return ['pnpm', ['exec']];
  if (pm === 'yarn') return ['yarn', []];
  if (pm === 'bun') return ['bunx', []];
  return ['npm', ['exec', '--']];
}

function safeWrite(path, content, force) {
  if (existsSync(path) && !force) {
    console.log(`skip existing ${path}`);
    return false;
  }
  mkdirSync(resolve(path, '..'), { recursive: true });
  writeFileSync(path, content, 'utf8');
  console.log(`wrote ${path}`);
  return true;
}

function inferDevScript(pkg) {
  const scripts = pkg?.scripts || {};
  for (const name of ['dev', 'start', 'serve']) {
    if (scripts[name]) return name;
  }
  return null;
}

function configContent({ baseUrl, testDir, devCommand }) {
  const webServer = devCommand
    ? `,
  webServer: {
    command: '${devCommand}',
    url: baseURL,
    reuseExistingServer: !process.env.CI,
    timeout: 120_000,
  }`
    : '';

  return `import { defineConfig, devices } from '@playwright/test';

const baseURL = process.env.PLAYWRIGHT_BASE_URL || '${baseUrl}';

export default defineConfig({
  testDir: './${testDir}',
  timeout: 30_000,
  expect: {
    timeout: 5_000,
  },
  fullyParallel: true,
  retries: process.env.CI ? 2 : 0,
  reporter: process.env.CI
    ? [['list'], ['html', { open: 'never' }], ['junit', { outputFile: 'test-results/junit.xml' }]]
    : [['list'], ['html']],
  use: {
    baseURL,
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
    {
      name: 'mobile-chrome',
      use: { ...devices['Pixel 5'] },
    },
  ]${webServer},
});
`;
}

function smokeSpecContent() {
  return `import { expect, test } from '@playwright/test';

test('entry page renders', async ({ page }) => {
  await page.goto('/');
  await expect(page.locator('body')).toBeVisible();

  const text = await page.locator('body').innerText();
  expect(text.trim().length).toBeGreaterThan(0);
});
`;
}

function installPlaywright(root, pm) {
  const [exec, prefix] = packageExec(pm);
  const addArgs = pm === 'pnpm'
    ? ['add', '-D', '@playwright/test']
    : pm === 'yarn'
      ? ['add', '--dev', '@playwright/test']
      : pm === 'bun'
        ? ['add', '--dev', '@playwright/test']
        : ['install', '-D', '@playwright/test'];

  let result = spawnSync(pm === 'npm' ? 'npm' : pm, addArgs, { cwd: root, stdio: 'inherit' });
  if (result.status !== 0) return result.status ?? 1;

  result = spawnSync(exec, [...prefix, 'playwright', 'install'], { cwd: root, stdio: 'inherit' });
  return result.status ?? 0;
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  const root = resolve(args.root);
  const pm = detectPackageManager(root);
  const packagePath = join(root, 'package.json');
  const pkg = readJson(packagePath);
  const devScript = inferDevScript(pkg);
  const devCommand = devScript ? packageRunCommand(pm, devScript) : null;

  safeWrite(join(root, 'playwright.config.ts'), configContent({
    baseUrl: args.baseUrl,
    testDir: args.testDir,
    devCommand,
  }), args.force);

  safeWrite(join(root, args.testDir, 'smoke.spec.ts'), smokeSpecContent(), args.force);

  if (pkg) {
    pkg.scripts = pkg.scripts || {};
    if (!pkg.scripts['test:e2e']) {
      pkg.scripts['test:e2e'] = 'playwright test';
      writeJson(packagePath, pkg);
      console.log('updated package.json script test:e2e');
    }
  }

  if (args.install) {
    const status = installPlaywright(root, pm);
    if (status !== 0) process.exit(status);
  } else {
    console.log(`next: install @playwright/test if needed, then run "${packageRunCommand(pm, 'test:e2e')}"`);
  }
}

main();
