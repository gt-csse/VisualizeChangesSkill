import { defineConfig } from '@playwright/test';

const port = 3100; // separate from the dev server, so tests never touch your memos

export default defineConfig({
  testDir: 'e2e',
  // The tests share one server and database, so run them one at a time
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [['list'], ['html', { open: 'never' }]] : 'list',
  use: {
    baseURL: `http://localhost:${port}`,
    trace: 'retain-on-failure',
  },
  // Build the app and serve it with a fresh in-memory database
  webServer: {
    command: 'npm run build && npm start',
    url: `http://localhost:${port}/api/memos`,
    env: { PORT: String(port), MEMOPAD_DB: ':memory:' },
    reuseExistingServer: false,
    timeout: 60_000,
  },
});
