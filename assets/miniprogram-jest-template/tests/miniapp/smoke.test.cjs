const automator = require('miniprogram-automator');

describe('mini program smoke', () => {
  let miniProgram;
  let page;

  beforeAll(async () => {
    const projectPath = process.env.MINIAPP_PROJECT_PATH || process.cwd();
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
    page = await miniProgram.reLaunch(process.env.MINIAPP_PAGE || '/pages/index/index');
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
