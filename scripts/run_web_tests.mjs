#!/usr/bin/env node
import { existsSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { spawnSync } from 'node:child_process';

function parseArgs(argv) {
  const args = {
    root: process.cwd(),
    headed: false,
    ui: false,
    debug: false,
    project: [],
    grep: null,
    file: [],
    baseUrl: null,
    lastFailed: false,
  };

  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === '--root') args.root = argv[++i];
    else if (arg === '--headed') args.headed = true;
    else if (arg === '--ui') args.ui = true;
    else if (arg === '--debug') args.debug = true;
    else if (arg === '--project') args.project.push(argv[++i]);
    else if (arg === '--grep' || arg === '-g') args.grep = argv[++i];
    else if (arg === '--file') args.file.push(argv[++i]);
    else if (arg === '--base-url') args.baseUrl = argv[++i];
    else if (arg === '--last-failed') args.lastFailed = true;
    else if (arg === '--help' || arg === '-h') {
      console.log('Usage: run_web_tests.mjs --root <project> [--headed] [--ui] [--debug] [--project chromium] [--grep text] [--file tests/e2e/smoke.spec.ts] [--base-url url] [--last-failed]');
      process.exit(0);
    } else {
      args.file.push(arg);
    }
  }

  return args;
}

function detectPackageManager(root) {
  if (existsSync(join(root, 'pnpm-lock.yaml'))) return 'pnpm';
  if (existsSync(join(root, 'yarn.lock'))) return 'yarn';
  if (existsSync(join(root, 'bun.lockb')) || existsSync(join(root, 'bun.lock'))) return 'bun';
  return 'npm';
}

function packageExec(pm) {
  if (pm === 'pnpm') return ['pnpm', ['exec']];
  if (pm === 'yarn') return ['yarn', []];
  if (pm === 'bun') return ['bunx', []];
  return ['npm', ['exec', '--']];
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  const root = resolve(args.root);
  const configExists = ['playwright.config.ts', 'playwright.config.js', 'playwright.config.mjs'].some((name) => existsSync(join(root, name)));

  if (!configExists) {
    console.error('No Playwright config found. Run scaffold_playwright.mjs first or point --root at the correct project.');
    process.exit(2);
  }

  const pm = detectPackageManager(root);
  const [cmd, prefix] = packageExec(pm);
  const playwrightArgs = ['playwright', 'test', ...args.file];

  for (const project of args.project) playwrightArgs.push('--project', project);
  if (args.grep) playwrightArgs.push('-g', args.grep);
  if (args.headed) playwrightArgs.push('--headed');
  if (args.ui) playwrightArgs.push('--ui');
  if (args.debug) playwrightArgs.push('--debug');
  if (args.lastFailed) playwrightArgs.push('--last-failed');

  const env = { ...process.env };
  if (args.baseUrl) env.PLAYWRIGHT_BASE_URL = args.baseUrl;

  const result = spawnSync(cmd, [...prefix, ...playwrightArgs], {
    cwd: root,
    env,
    stdio: 'inherit',
  });

  process.exit(result.status ?? 1);
}

main();
