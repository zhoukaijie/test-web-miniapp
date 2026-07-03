#!/usr/bin/env node
import { existsSync, readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { spawnSync } from 'node:child_process';

function parseArgs(argv) {
  const args = {
    root: process.cwd(),
    projectPath: null,
    cliPath: null,
    page: null,
    port: null,
    jsonOutput: null,
    file: [],
  };

  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === '--root') args.root = argv[++i];
    else if (arg === '--project-path') args.projectPath = argv[++i];
    else if (arg === '--cli-path') args.cliPath = argv[++i];
    else if (arg === '--page') args.page = argv[++i];
    else if (arg === '--port') args.port = argv[++i];
    else if (arg === '--json-output') args.jsonOutput = argv[++i];
    else if (arg === '--file') args.file.push(argv[++i]);
    else if (arg === '--help' || arg === '-h') {
      console.log('Usage: run_miniprogram_tests.mjs --root <project> [--project-path <mini-program-root>] [--cli-path <devtools cli>] [--page /pages/index/index] [--port 9420] [--json-output report.json] [--file tests/miniapp/smoke.test.cjs]');
      process.exit(0);
    } else {
      args.file.push(arg);
    }
  }

  return args;
}

function readJson(path) {
  if (!existsSync(path)) return null;
  return JSON.parse(readFileSync(path, 'utf8'));
}

function detectPackageManager(root) {
  if (existsSync(join(root, 'pnpm-lock.yaml'))) return 'pnpm';
  if (existsSync(join(root, 'yarn.lock'))) return 'yarn';
  if (existsSync(join(root, 'bun.lockb')) || existsSync(join(root, 'bun.lock'))) return 'bun';
  return 'npm';
}

function runScriptCommand(pm, scriptName, extraArgs) {
  if (pm === 'pnpm') return ['pnpm', ['run', scriptName, '--', ...extraArgs]];
  if (pm === 'yarn') return ['yarn', [scriptName, ...extraArgs]];
  if (pm === 'bun') return ['bun', ['run', scriptName, ...extraArgs]];
  return ['npm', ['run', scriptName, '--', ...extraArgs]];
}

function execJestCommand(pm, extraArgs) {
  if (pm === 'pnpm') return ['pnpm', ['exec', 'jest', ...extraArgs]];
  if (pm === 'yarn') return ['yarn', ['jest', ...extraArgs]];
  if (pm === 'bun') return ['bunx', ['jest', ...extraArgs]];
  return ['npm', ['exec', '--', 'jest', ...extraArgs]];
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  const root = resolve(args.root);
  const packageJson = readJson(join(root, 'package.json'));
  const pm = detectPackageManager(root);

  const jestArgs = [];
  if (args.file.length > 0) {
    jestArgs.push(...args.file);
  }
  if (args.jsonOutput) {
    jestArgs.push('--json', `--outputFile=${args.jsonOutput}`);
  }

  let command;
  if (packageJson?.scripts?.['test:miniapp']) {
    command = runScriptCommand(pm, 'test:miniapp', jestArgs);
  } else if (existsSync(join(root, 'jest.miniapp.config.cjs'))) {
    command = execJestCommand(pm, ['-c', 'jest.miniapp.config.cjs', '--runInBand', ...jestArgs]);
  } else {
    console.error('No mini program Jest setup found. Run scaffold_miniprogram_tests.mjs first.');
    process.exit(2);
  }

  const env = { ...process.env };
  if (args.projectPath) env.MINIAPP_PROJECT_PATH = resolve(args.projectPath);
  if (args.cliPath) env.WECHAT_DEVTOOLS_CLI = resolve(args.cliPath);
  if (args.page) env.MINIAPP_PAGE = args.page;
  if (args.port) env.MINIAPP_AUTOMATOR_PORT = String(args.port);

  const result = spawnSync(command[0], command[1], {
    cwd: root,
    env,
    stdio: 'inherit',
  });

  process.exit(result.status ?? 1);
}

main();
