#!/usr/bin/env node
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { spawnSync } from 'node:child_process';

function parseArgs(argv) {
  const args = {
    root: process.cwd(),
    projectPath: null,
    testDir: 'tests/miniapp',
    page: '/pages/index/index',
    force: false,
    install: false,
  };

  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === '--root') args.root = argv[++i];
    else if (arg === '--project-path') args.projectPath = argv[++i];
    else if (arg === '--test-dir') args.testDir = argv[++i];
    else if (arg === '--page') args.page = argv[++i];
    else if (arg === '--force') args.force = true;
    else if (arg === '--install') args.install = true;
    else if (arg === '--help' || arg === '-h') {
      console.log('Usage: scaffold_miniprogram_tests.mjs --root <project> [--project-path <mini-program-root>] [--page /pages/index/index] [--test-dir tests/miniapp] [--force] [--install]');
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

function inferProjectPath(root, explicitProjectPath) {
  if (explicitProjectPath) return resolve(explicitProjectPath);

  const projectConfig = readJson(join(root, 'project.config.json'));
  if (projectConfig?.miniprogramRoot) {
    return resolve(root, projectConfig.miniprogramRoot);
  }

  for (const candidate of ['miniprogram', 'dist/weapp', 'dist/build/mp-weixin', 'dist']) {
    if (existsSync(join(root, candidate, 'app.json')) || existsSync(join(root, candidate, 'project.config.json'))) {
      return resolve(root, candidate);
    }
  }

  return root;
}

function jestConfigContent(testDir) {
  return `module.exports = {
  testEnvironment: 'node',
  testMatch: ['<rootDir>/${testDir}/**/*.test.cjs'],
  testTimeout: 60000,
  verbose: true,
};
`;
}

function smokeTestContent(defaultProjectPath, defaultPage) {
  return `const automator = require('miniprogram-automator');

describe('mini program smoke', () => {
  let miniProgram;
  let page;

  beforeAll(async () => {
    const projectPath = process.env.MINIAPP_PROJECT_PATH || ${JSON.stringify(defaultProjectPath)};
    const launchOptions = {
      projectPath,
      timeout: 30000,
    };

    if (process.env.WECHAT_DEVTOOLS_CLI) {
      launchOptions.cliPath = process.env.WECHAT_DEVTOOLS_CLI;
    }

    if (process.env.MINIAPP_AUTOMATOR_PORT) {
      launchOptions.port = Number(process.env.MINIAPP_AUTOMATOR_PORT);
    }

    miniProgram = await automator.launch(launchOptions);
    page = await miniProgram.reLaunch(process.env.MINIAPP_PAGE || ${JSON.stringify(defaultPage)});
    await page.waitFor(1000);
  }, 60000);

  afterAll(async () => {
    if (miniProgram) {
      await miniProgram.close();
    }
  });

  test('opens a page', async () => {
    const stack = await miniProgram.pageStack();
    expect(stack.length).toBeGreaterThan(0);

    const data = await page.data();
    expect(data).toBeDefined();
  });
});
`;
}

function installDependencies(root, pm) {
  const addArgs = pm === 'pnpm'
    ? ['add', '-D', 'jest', 'miniprogram-automator']
    : pm === 'yarn'
      ? ['add', '--dev', 'jest', 'miniprogram-automator']
      : pm === 'bun'
        ? ['add', '--dev', 'jest', 'miniprogram-automator']
        : ['install', '-D', 'jest', 'miniprogram-automator'];

  const result = spawnSync(pm === 'npm' ? 'npm' : pm, addArgs, { cwd: root, stdio: 'inherit' });
  return result.status ?? 0;
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  const root = resolve(args.root);
  const pm = detectPackageManager(root);
  const packagePath = join(root, 'package.json');
  const pkg = readJson(packagePath);
  const projectPath = inferProjectPath(root, args.projectPath);

  safeWrite(join(root, 'jest.miniapp.config.cjs'), jestConfigContent(args.testDir), args.force);
  safeWrite(join(root, args.testDir, 'smoke.test.cjs'), smokeTestContent(projectPath, args.page), args.force);

  if (pkg) {
    pkg.scripts = pkg.scripts || {};
    if (!pkg.scripts['test:miniapp']) {
      pkg.scripts['test:miniapp'] = 'jest -c jest.miniapp.config.cjs --runInBand';
      writeJson(packagePath, pkg);
      console.log('updated package.json script test:miniapp');
    }
  }

  if (args.install) {
    const status = installDependencies(root, pm);
    if (status !== 0) process.exit(status);
  } else {
    console.log('next: install jest and miniprogram-automator if needed.');
    console.log(`next: MINIAPP_PROJECT_PATH=${projectPath} ${packageRunCommand(pm, 'test:miniapp')}`);
  }
}

main();
