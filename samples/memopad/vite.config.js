import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    // Forward API calls to the Express server during development
    proxy: { '/api': 'http://localhost:3001' },
  },
  test: {
    include: ['test/**/*.test.js'], // e2e/ is for Playwright
    // Each test file gets a fresh in-memory database
    env: { MEMOPAD_DB: ':memory:' },
  },
});
